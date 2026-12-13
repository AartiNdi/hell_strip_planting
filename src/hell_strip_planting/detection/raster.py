"""Explainable spectral and geometry baseline for raster-only detection."""

from dataclasses import dataclass, field
from itertools import pairwise
from math import atan2, cos, sin
from typing import Any

import numpy as np
from rasterio.crs import CRS
from rasterio.errors import CRSError
from rasterio.features import geometry_mask, shapes
from rasterio.transform import Affine
from rasterio.warp import transform_geom

from hell_strip_planting.contracts import (
    AreaSearchResponse,
    HellStripFeature,
    HellStripProperties,
    PolygonGeometry,
)
from hell_strip_planting.detection.models import (
    DetectionInputError,
    DetectorConfig,
)
from hell_strip_planting.imagery import ClippedImagery


@dataclass(frozen=True, slots=True)
class RasterHeuristicDetector:
    """Detect elongated vegetation regions using NDVI and projected geometry."""

    config: DetectorConfig = field(default_factory=DetectorConfig)

    def detect(self, image: ClippedImagery) -> AreaSearchResponse:
        """Return GeoJSON candidates for one clipped raster."""
        return detect_candidates(image, self.config)


def detect_candidates(
    image: ClippedImagery, config: DetectorConfig | None = None
) -> AreaSearchResponse:
    """Detect candidate vegetation strips and return EPSG:4326 GeoJSON.

    Confidence combines NDVI strength (70%) and elongation (30%). It is an
    explainable heuristic score, not a calibrated probability.
    """
    active_config = config or DetectorConfig()
    pixels, transform, source_crs, metres_per_unit = _validate_image(image)
    vegetation, ndvi = _vegetation_mask(image, pixels, active_config)
    if not vegetation.any():
        return AreaSearchResponse(features=[])

    candidates: list[HellStripFeature] = []
    for geometry, _value in shapes(
        vegetation.astype(np.uint8),
        mask=vegetation,
        connectivity=4,
        transform=transform,
    ):
        if geometry.get("type") != "Polygon":
            continue
        coordinates = _polygon_coordinates(geometry)
        if not coordinates:
            continue

        area_m2 = _polygon_area(coordinates) * metres_per_unit**2
        rectangle = _minimum_rotated_rectangle_sides(coordinates[0])
        if rectangle is None:
            continue
        width_m = min(rectangle) * metres_per_unit
        length_m = max(rectangle) * metres_per_unit
        if width_m <= 0:
            continue
        elongation = length_m / width_m
        if not _passes_geometry_filters(area_m2, width_m, elongation, active_config):
            continue

        component = (
            geometry_mask(
                [geometry],
                out_shape=vegetation.shape,
                transform=transform,
                invert=True,
            )
            & vegetation
        )
        mean_ndvi = float(ndvi[component].mean())
        confidence = _confidence(mean_ndvi, elongation, active_config)
        output_geometry = transform_geom(
            source_crs,
            "EPSG:4326",
            geometry,
            precision=9,
        )
        polygon = PolygonGeometry.model_validate(output_geometry)
        candidates.append(
            HellStripFeature(
                id=f"strip-{len(candidates) + 1:03d}",
                geometry=polygon,
                properties=HellStripProperties(
                    area_m2=round(area_m2, 3),
                    estimated_width_m=round(width_m, 3),
                    confidence=confidence,
                ),
            )
        )

    return AreaSearchResponse(features=candidates)


def _validate_image(
    image: ClippedImagery,
) -> tuple[np.ndarray, Affine, CRS, float]:
    pixels = np.asarray(image.pixels)
    if pixels.ndim != 3 or pixels.shape[1] == 0 or pixels.shape[2] == 0:
        raise DetectionInputError(
            "Detector input must have bands, height, and width dimensions."
        )
    if pixels.shape[0] != len(image.band_order):
        raise DetectionInputError("Band names must match the raster band count.")
    if len(image.transform) != 6:
        raise DetectionInputError("Raster transform must contain six values.")

    try:
        source_crs = CRS.from_user_input(image.crs)
    except CRSError as error:
        raise DetectionInputError("Raster coordinate system is invalid.") from error
    if not source_crs.is_projected:
        raise DetectionInputError(
            "Detector input must use a projected coordinate system."
        )
    _unit_name, metres_per_unit = source_crs.linear_units_factor
    return pixels, Affine(*image.transform), source_crs, float(metres_per_unit)


def _vegetation_mask(
    image: ClippedImagery, pixels: np.ndarray, config: DetectorConfig
) -> tuple[np.ndarray, np.ndarray]:
    try:
        red_index = image.band_order.index("red")
        nir_index = image.band_order.index("nir")
    except ValueError as error:
        raise DetectionInputError(
            "Raster-only detection requires red and NIR bands."
        ) from error

    red = pixels[red_index].astype(np.float64)
    nir = pixels[nir_index].astype(np.float64)
    valid = np.isfinite(red) & np.isfinite(nir)
    if image.nodata is not None:
        valid &= (red != image.nodata) & (nir != image.nodata)

    denominator = nir + red
    valid &= np.abs(denominator) > np.finfo(np.float64).eps
    ndvi = np.full(red.shape, -1.0, dtype=np.float64)
    np.divide(nir - red, denominator, out=ndvi, where=valid)
    return valid & (ndvi >= config.ndvi_threshold), ndvi


def _polygon_coordinates(
    geometry: dict[str, Any],
) -> list[list[tuple[float, float]]]:
    raw_coordinates = geometry.get("coordinates")
    if not isinstance(raw_coordinates, (list, tuple)):
        return []
    rings: list[list[tuple[float, float]]] = []
    for raw_ring in raw_coordinates:
        if not isinstance(raw_ring, (list, tuple)):
            return []
        ring = [(float(position[0]), float(position[1])) for position in raw_ring]
        if len(ring) < 4:
            return []
        rings.append(ring)
    return rings


def _ring_area(ring: list[tuple[float, float]]) -> float:
    return 0.5 * abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in pairwise(ring)))


def _polygon_area(rings: list[list[tuple[float, float]]]) -> float:
    outer_area = _ring_area(rings[0])
    return max(0.0, outer_area - sum(_ring_area(ring) for ring in rings[1:]))


def _convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    unique = sorted(set(points))
    if len(unique) <= 1:
        return unique

    def cross(
        origin: tuple[float, float],
        first: tuple[float, float],
        second: tuple[float, float],
    ) -> float:
        return (first[0] - origin[0]) * (second[1] - origin[1]) - (
            first[1] - origin[1]
        ) * (second[0] - origin[0])

    lower: list[tuple[float, float]] = []
    for point in unique:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    upper: list[tuple[float, float]] = []
    for point in reversed(unique):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    return lower[:-1] + upper[:-1]


def _minimum_rotated_rectangle_sides(
    ring: list[tuple[float, float]],
) -> tuple[float, float] | None:
    hull = _convex_hull(ring[:-1] if ring[0] == ring[-1] else ring)
    if len(hull) < 3:
        return None

    best: tuple[float, float] | None = None
    best_area = float("inf")
    for start, end in zip(hull, hull[1:] + hull[:1], strict=True):
        angle = atan2(end[1] - start[1], end[0] - start[0])
        cosine = cos(angle)
        sine = sin(angle)
        rotated_x = [x * cosine + y * sine for x, y in hull]
        rotated_y = [-x * sine + y * cosine for x, y in hull]
        side_x = max(rotated_x) - min(rotated_x)
        side_y = max(rotated_y) - min(rotated_y)
        area = side_x * side_y
        if area < best_area:
            best_area = area
            best = (side_x, side_y)
    return best


def _passes_geometry_filters(
    area_m2: float,
    width_m: float,
    elongation: float,
    config: DetectorConfig,
) -> bool:
    return (
        config.min_area_m2 <= area_m2 <= config.max_area_m2
        and config.min_width_m <= width_m <= config.max_width_m
        and elongation >= config.min_elongation
    )


def _confidence(mean_ndvi: float, elongation: float, config: DetectorConfig) -> float:
    spectral = float(
        np.clip(
            (mean_ndvi - config.ndvi_threshold) / (1.0 - config.ndvi_threshold),
            0.0,
            1.0,
        )
    )
    geometry = float(
        np.clip(
            (elongation - config.min_elongation)
            / (config.target_elongation - config.min_elongation),
            0.0,
            1.0,
        )
    )
    return round(0.7 * spectral + 0.3 * geometry, 6)
