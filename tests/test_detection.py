from datetime import UTC, datetime
from typing import cast

import numpy as np
import pytest
from fastapi.testclient import TestClient
from rasterio.transform import from_origin

from hell_strip_planting.contracts import (
    AREA_SEARCH_REQUEST_EXAMPLE,
    AreaSearchResponse,
    BoundingBox,
)
from hell_strip_planting.detection import (
    DetectionInputError,
    Detector,
    DetectorConfig,
    RasterHeuristicDetector,
    detect_candidates,
)
from hell_strip_planting.health import app, get_detector, get_imagery_service
from hell_strip_planting.imagery import ClippedImagery, ImageryItem, ImageryResult


def synthetic_image(*, include_strip: bool = True) -> ClippedImagery:
    pixels = np.zeros((4, 20, 24), dtype=np.uint16)
    pixels[0] = 200
    pixels[1] = 100
    pixels[2] = 100
    pixels[3] = 100
    if include_strip:
        pixels[0, 5:8, 2:18] = 50
        pixels[1, 5:8, 2:18] = 140
        pixels[2, 5:8, 2:18] = 50
        pixels[3, 5:8, 2:18] = 200
    transform = from_origin(500_000, 3_350_000, 1, 1)
    return ClippedImagery(
        pixels=pixels,
        crs="EPSG:26915",
        transform=tuple(transform)[:6],
        band_order=("red", "green", "blue", "nir"),
        nodata=None,
    )


def test_detector_returns_measured_epsg4326_candidate() -> None:
    result = detect_candidates(synthetic_image())

    assert result.type == "FeatureCollection"
    assert len(result.features) == 1
    candidate = result.features[0]
    assert candidate.id == "strip-001"
    assert candidate.properties.area_m2 == pytest.approx(48.0)
    assert candidate.properties.estimated_width_m == pytest.approx(3.0)
    assert candidate.properties.confidence == pytest.approx(0.605556)
    assert candidate.geometry.type == "Polygon"
    assert candidate.geometry.coordinates[0][0] == candidate.geometry.coordinates[0][-1]
    for longitude, latitude in candidate.geometry.coordinates[0]:
        assert -180 <= longitude <= 180
        assert -90 <= latitude <= 90


@pytest.mark.parametrize(
    "config",
    [
        DetectorConfig(min_area_m2=50),
        DetectorConfig(max_width_m=2),
        DetectorConfig(min_elongation=6, target_elongation=8),
    ],
)
def test_detector_applies_configurable_geometry_filters(
    config: DetectorConfig,
) -> None:
    assert detect_candidates(synthetic_image(), config).features == []


def test_detector_returns_empty_collection_for_no_vegetation() -> None:
    result = RasterHeuristicDetector().detect(synthetic_image(include_strip=False))

    assert result == AreaSearchResponse(features=[])


def test_detector_filters_degenerate_single_pixel_region() -> None:
    image = synthetic_image(include_strip=False)
    image.pixels[0, 5, 5] = 50
    image.pixels[3, 5, 5] = 200

    assert detect_candidates(image).features == []


def test_detector_rejects_empty_or_unprojected_input() -> None:
    image = synthetic_image()
    empty = ClippedImagery(
        pixels=np.empty((4, 0, 0), dtype=np.uint8),
        crs=image.crs,
        transform=image.transform,
        band_order=image.band_order,
        nodata=image.nodata,
    )
    geographic = ClippedImagery(
        pixels=image.pixels,
        crs="EPSG:4326",
        transform=image.transform,
        band_order=image.band_order,
        nodata=image.nodata,
    )

    with pytest.raises(DetectionInputError, match="bands, height, and width"):
        detect_candidates(empty)
    with pytest.raises(DetectionInputError, match="projected coordinate system"):
        detect_candidates(geographic)


def test_detector_requires_red_and_nir_bands() -> None:
    image = synthetic_image()
    rgb = ClippedImagery(
        pixels=image.pixels[:3],
        crs=image.crs,
        transform=image.transform,
        band_order=("red", "green", "blue"),
        nodata=image.nodata,
    )

    with pytest.raises(DetectionInputError, match="red and NIR"):
        detect_candidates(rgb)


def test_detector_config_rejects_invalid_thresholds() -> None:
    with pytest.raises(ValueError, match="NDVI"):
        DetectorConfig(ndvi_threshold=1)
    with pytest.raises(ValueError, match="Area"):
        DetectorConfig(min_area_m2=10, max_area_m2=5)
    with pytest.raises(ValueError, match="Target elongation"):
        DetectorConfig(min_elongation=2, target_elongation=2)


class FakeImageryService:
    def __init__(self, image: ClippedImagery) -> None:
        self.image = image
        self.calls: list[tuple[BoundingBox, int | None]] = []

    def fetch(self, bbox: BoundingBox, year: int | None = None) -> ImageryResult:
        self.calls.append((bbox, year))
        return ImageryResult(
            item=ImageryItem(
                item_id="synthetic",
                acquired_at=datetime(2024, 1, 1, tzinfo=UTC),
                bbox=bbox.root,
                asset_href="memory://synthetic",
            ),
            image=self.image,
        )


def test_area_search_composes_replaceable_imagery_and_detector_boundaries() -> None:
    imagery = FakeImageryService(synthetic_image())
    detector = RasterHeuristicDetector()
    app.dependency_overrides[get_imagery_service] = lambda: imagery
    app.dependency_overrides[get_detector] = lambda: cast(Detector, detector)
    try:
        response = TestClient(app, base_url="http://127.0.0.1").post(
            "/api/areas/search", json=AREA_SEARCH_REQUEST_EXAMPLE
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    result = AreaSearchResponse.model_validate(response.json())
    assert len(result.features) == 1
    assert imagery.calls[0][1] == 2024
    assert "preview" not in response.json()


@pytest.mark.parametrize("include_strip", [True, False])
def test_area_search_preview_uses_same_clip_once(include_strip: bool) -> None:
    imagery = FakeImageryService(synthetic_image(include_strip=include_strip))
    app.dependency_overrides[get_imagery_service] = lambda: imagery
    try:
        response = TestClient(app, base_url="http://127.0.0.1").post(
            "/api/areas/search?include_preview=true", json=AREA_SEARCH_REQUEST_EXAMPLE
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    result = AreaSearchResponse.model_validate(response.json())
    assert len(imagery.calls) == 1
    assert bool(result.features) is include_strip
    assert result.preview is not None
    assert result.preview.item_id == "synthetic"
    assert result.preview.png_base64
    assert "memory://" not in response.text


def test_area_search_preview_failure_returns_shared_error() -> None:
    original = synthetic_image()
    # Detection only requires red and NIR; the RGB preview also needs blue.
    image = ClippedImagery(
        pixels=original.pixels[[0, 1, 3]],
        band_order=("red", "green", "nir"),
        crs=original.crs,
        transform=original.transform,
        nodata=None,
    )
    imagery = FakeImageryService(image)
    app.dependency_overrides[get_imagery_service] = lambda: imagery
    try:
        response = TestClient(app, base_url="http://127.0.0.1").post(
            "/api/areas/search?include_preview=true", json=AREA_SEARCH_REQUEST_EXAMPLE
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json()["error"]["details"] == {"stage": "preview"}
    assert "memory://" not in response.text
