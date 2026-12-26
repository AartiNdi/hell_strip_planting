"""Typed API contracts for the Hell Strip Identifier application."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from math import cos, isclose, isfinite, radians
from typing import Annotated, Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, RootModel, model_validator

MAX_SEARCH_SIDE_M = 500.0
MAX_SEARCH_AREA_M2 = 250_000.0
WGS84_SPHERE_RADIUS_M = 6_378_137.0
_SIDE_COMPARISON_TOLERANCE_M = 1e-6
_AREA_COMPARISON_TOLERANCE_M2 = 1e-3
SEARCH_AREA_CRS_DESCRIPTION = (
    "Source coordinates are EPSG:4326 and measurements use a custom spherical "
    "equidistant cylindrical projected CRS centered on the bounding box, with "
    "latitude of true scale at the box midpoint and radius 6378137 metres."
)

HEALTH_RESPONSE_EXAMPLE: dict[str, Any] = {"status": "ok"}
AREA_SEARCH_REQUEST_EXAMPLE: dict[str, Any] = {
    "bbox": [-95.4115, 30.2165, -95.4105, 30.2175],
    "year": 2024,
}
AREA_SEARCH_RESPONSE_EXAMPLE: dict[str, Any] = {
    "type": "FeatureCollection",
    "features": [
        {
            "type": "Feature",
            "id": "strip-001",
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [-95.4112, 30.2168],
                        [-95.4109, 30.2168],
                        [-95.4109, 30.2170],
                        [-95.4112, 30.2170],
                        [-95.4112, 30.2168],
                    ]
                ],
            },
            "properties": {
                "area_m2": 48.2,
                "estimated_width_m": 2.4,
                "confidence": 0.72,
            },
        }
    ],
}
IMAGERY_SEARCH_RESPONSE_EXAMPLE: dict[str, Any] = {
    "item_id": "tx_m_3009564_ne_15_060_20240101",
    "acquired_at": "2024-01-01T16:30:00Z",
    "footprint": {
        "type": "Polygon",
        "coordinates": [
            [
                [-95.4115, 30.2165],
                [-95.4105, 30.2165],
                [-95.4105, 30.2175],
                [-95.4115, 30.2175],
                [-95.4115, 30.2165],
            ]
        ],
    },
    "source_crs": "EPSG:26915",
    "width_px": 111,
    "height_px": 111,
    "band_order": ["red", "green", "blue", "nir"],
}
PLANT_RECOMMENDATIONS_RESPONSE_EXAMPLE: dict[str, Any] = {
    "strip_id": "strip-001",
    "location": {
        "county_fips": "48339",
        "county_name": "Montgomery County",
        "state_code": "TX",
        "provenance": [
            {
                "source_name": "US Census Geocoder",
                "source_record_id": "48339",
                "source_url": "https://geocoding.geo.census.gov/geocoder/",
                "outcome": "county_resolved",
            }
        ],
    },
    "source_total": 2,
    "offset": 0,
    "next_offset": 1,
    "omissions": {"native_status": 0, "invasive_status": 0, "identity": 0},
    "recommendations": [
        {
            "common_name": "winter bentgrass",
            "scientific_name": "Agrostis hyemalis (Walter) Britton, Sterns & Poggenb.",
            "native_status": "native",
            "invasive_status": "not_listed_in_checked_sources",
            "attributes": {
                "mature_height_m": 1.0668,
                "shade_tolerance": "Medium",
                "drought_tolerance": "Low",
                "growth_habits": ["Graminoid"],
                "growth_form": "Bunch",
            },
            "missing_attributes": ["mature_width_m", "pollinator_value"],
            "provenance": [
                {
                    "source_name": "Rootfast (USDA PLANTS)",
                    "source_record_id": "AGHY",
                    "source_url": "https://api.rootfast.org/v1/plants/AGHY",
                    "outcome": "county_native",
                },
                {
                    "source_name": "Rootfast (USDA PLANTS)",
                    "source_record_id": "AGHY",
                    "source_url": "https://api.rootfast.org/v1/plants/AGHY/synonyms",
                    "outcome": "synonyms_checked",
                },
                {
                    "source_name": "Texas Department of Agriculture",
                    "outcome": "not_listed",
                },
                {
                    "source_name": "Texas Invasive Species Institute",
                    "outcome": "not_listed",
                },
            ],
        }
    ],
}
INVALID_REQUEST_ERROR_EXAMPLE: dict[str, Any] = {
    "error": {
        "code": "invalid_request",
        "message": "Request validation failed.",
        "details": {},
    }
}
OVERSIZE_BOUNDS_ERROR_EXAMPLE: dict[str, Any] = {
    "error": {
        "code": "search_area_too_large",
        "message": (
            "Bounding box exceeds the 500 metre side or 250000 square metre "
            "search-area limit."
        ),
        "details": {
            "max_side_m": 500.0,
            "max_area_m2": 250000.0,
        },
    }
}
NO_COVERAGE_ERROR_EXAMPLE: dict[str, Any] = {
    "error": {
        "code": "no_coverage",
        "message": "No suitable imagery covers the requested area.",
        "details": {},
    }
}
UPSTREAM_FAILURE_ERROR_EXAMPLE: dict[str, Any] = {
    "error": {
        "code": "upstream_failure",
        "message": "An upstream service could not complete the request.",
        "details": {},
    }
}
PLANT_NO_COVERAGE_ERROR_EXAMPLE: dict[str, Any] = {
    "error": {
        "code": "no_coverage",
        "message": "Plant recommendations currently cover Texas counties only.",
        "details": {},
    }
}

Position = tuple[float, float]
LinearRing = Annotated[list[Position], Field(min_length=4)]
PolygonCoordinates = Annotated[list[LinearRing], Field(min_length=1)]
ContractScalar = str | int | float | bool | None


class ContractModel(BaseModel):
    """Base configuration shared by object-shaped API contracts."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class HealthResponse(ContractModel):
    """Stable health-check response."""

    model_config = ConfigDict(
        extra="forbid", json_schema_extra={"examples": [HEALTH_RESPONSE_EXAMPLE]}
    )

    status: Literal["ok"] = "ok"


class BoundingBox(RootModel[tuple[float, float, float, float]]):
    """EPSG:4326 bounds in ``[west, south, east, north]`` order."""

    root: tuple[float, float, float, float] = Field(
        description=(
            "EPSG:4326 coordinates in [west, south, east, north] order. "
            "Antimeridian-crossing boxes are not supported in the US-first API."
        ),
        examples=[AREA_SEARCH_REQUEST_EXAMPLE["bbox"]],
    )

    @model_validator(mode="after")
    def validate_bounds(self) -> Self:
        """Require finite, ordered longitude and latitude values."""
        west, south, east, north = self.root
        if not all(isfinite(value) for value in self.root):
            raise ValueError("Bounding-box coordinates must be finite.")
        if not (-180.0 <= west <= 180.0 and -180.0 <= east <= 180.0):
            raise ValueError("Bounding-box longitudes must be between -180 and 180.")
        if not (-90.0 <= south <= 90.0 and -90.0 <= north <= 90.0):
            raise ValueError("Bounding-box latitudes must be between -90 and 90.")
        if west >= east:
            raise ValueError("Bounding-box west must be less than east.")
        if south >= north:
            raise ValueError("Bounding-box south must be less than north.")
        return self

    @property
    def west(self) -> float:
        """Return the western longitude."""
        return self.root[0]

    @property
    def south(self) -> float:
        """Return the southern latitude."""
        return self.root[1]

    @property
    def east(self) -> float:
        """Return the eastern longitude."""
        return self.root[2]

    @property
    def north(self) -> float:
        """Return the northern latitude."""
        return self.root[3]


class AreaSearchRequest(ContractModel):
    """Request a bounded area search."""

    model_config = ConfigDict(
        extra="forbid", json_schema_extra={"examples": [AREA_SEARCH_REQUEST_EXAMPLE]}
    )

    bbox: BoundingBox = Field(
        description=(
            "Search bounds. The size cap is measured using the documented local "
            "projected CRS before any imagery operation."
        )
    )
    year: int | None = Field(
        default=None,
        ge=1900,
        le=9999,
        description="Optional preferred imagery acquisition year.",
    )


class PolygonGeometry(ContractModel):
    """A two-dimensional GeoJSON Polygon in EPSG:4326."""

    type: Literal["Polygon"] = "Polygon"
    coordinates: PolygonCoordinates = Field(
        description=(
            "Closed linear rings of [longitude, latitude] positions in WGS84 / "
            "EPSG:4326."
        )
    )

    @model_validator(mode="after")
    def validate_rings(self) -> Self:
        """Require closed rings with finite EPSG:4326 positions."""
        for ring in self.coordinates:
            if ring[0] != ring[-1]:
                raise ValueError("GeoJSON polygon rings must be closed.")
            for longitude, latitude in ring:
                if not isfinite(longitude) or not isfinite(latitude):
                    raise ValueError("GeoJSON positions must be finite.")
                if not -180.0 <= longitude <= 180.0:
                    raise ValueError("GeoJSON longitude must be between -180 and 180.")
                if not -90.0 <= latitude <= 90.0:
                    raise ValueError("GeoJSON latitude must be between -90 and 90.")
        return self


class ImagerySearchResponse(ContractModel):
    """Safe metadata for one clipped image; signed asset URLs are never exposed."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [IMAGERY_SEARCH_RESPONSE_EXAMPLE]},
    )

    item_id: str = Field(min_length=1)
    acquired_at: datetime
    footprint: PolygonGeometry = Field(
        description="Requested EPSG:4326 bounds represented as a GeoJSON polygon."
    )
    source_crs: str = Field(
        min_length=1,
        description="Native projected CRS retained by the clipped raster window.",
    )
    width_px: int = Field(gt=0)
    height_px: int = Field(gt=0)
    band_order: Annotated[list[str], Field(min_length=1)]


class HellStripProperties(ContractModel):
    """Measured and heuristic properties for one candidate strip."""

    area_m2: float = Field(
        gt=0, description="Projected candidate area in square metres."
    )
    estimated_width_m: float = Field(
        gt=0,
        description=(
            "Short side of the minimum rotated rectangle in the detector's "
            "documented projected CRS, in metres."
        ),
    )
    confidence: float = Field(
        ge=0,
        le=1,
        description="Documented heuristic score, not a calibrated probability.",
    )


class HellStripFeature(ContractModel):
    """A GeoJSON Feature representing one candidate hell strip."""

    type: Literal["Feature"] = "Feature"
    id: str = Field(min_length=1)
    geometry: PolygonGeometry
    properties: HellStripProperties


class ImageryPreview(ContractModel):
    """Bounded RGB PNG with georeferencing and acquisition provenance."""

    item_id: str = Field(min_length=1)
    acquired_at: datetime
    png_base64: str = Field(min_length=1, description="Base64-encoded RGBA PNG.")
    width_px: int = Field(gt=0, le=1024)
    height_px: int = Field(gt=0, le=1024)
    coordinates: tuple[Position, Position, Position, Position] = Field(
        description=(
            "EPSG:4326 longitude/latitude image corners in top-left, top-right, "
            "bottom-right, bottom-left order. The raster is north-up in EPSG:3857."
        )
    )


class AreaSearchResponse(ContractModel):
    """GeoJSON FeatureCollection of candidate strips in EPSG:4326."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [AREA_SEARCH_RESPONSE_EXAMPLE]},
    )

    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[HellStripFeature] = Field(
        description=(
            "Candidate polygons whose coordinates use longitude/latitude order in "
            "WGS84 / EPSG:4326."
        )
    )
    preview: ImageryPreview | None = Field(
        default=None,
        description="Optional imagery preview from the same clipped detector input.",
    )


class PlantProvenance(ContractModel):
    """Source record supporting a plant recommendation."""

    source_name: str = Field(min_length=1)
    source_record_id: str | None = None
    source_url: str | None = Field(
        default=None,
        description="Public source URL when the accepted provider supplies one.",
    )
    outcome: Literal[
        "county_resolved",
        "county_native",
        "synonyms_checked",
        "not_listed",
        "county_centroid_zone",
        "unavailable",
    ]


class PlantLocation(ContractModel):
    """County context for the selected location."""

    county_fips: str = Field(pattern=r"^48\d{3}$")
    county_name: str = Field(min_length=1)
    state_code: Literal["TX"] = "TX"
    hardiness_zone: str | None = Field(
        default=None,
        description="Approximate USDA zone at the county centroid, when available.",
    )
    provenance: Annotated[list[PlantProvenance], Field(min_length=1)]


class PlantAttributes(ContractModel):
    """Descriptive source attributes; null means unavailable."""

    mature_height_m: float | None = Field(default=None, gt=0)
    shade_tolerance: str | None = None
    drought_tolerance: str | None = None
    growth_habits: list[str] | None = None
    growth_form: str | None = None
    mature_width_m: float | None = Field(default=None, gt=0)
    pollinator_value: str | None = None


class PlantRecommendation(ContractModel):
    """Provider-neutral plant recommendation contract."""

    common_name: str | None = Field(default=None, min_length=1)
    scientific_name: str = Field(min_length=1)
    native_status: Literal["native"] = "native"
    invasive_status: Literal["not_listed_in_checked_sources"] = (
        "not_listed_in_checked_sources"
    )
    attributes: PlantAttributes
    missing_attributes: list[str] = Field(
        description="Names of unavailable descriptive attributes."
    )
    provenance: Annotated[list[PlantProvenance], Field(min_length=1)]


class PlantOmissions(ContractModel):
    """Taxa omitted from the evaluated source page."""

    native_status: int = Field(default=0, ge=0)
    invasive_status: int = Field(default=0, ge=0)
    identity: int = Field(default=0, ge=0)


class PlantRecommendationsResponse(ContractModel):
    """Eligible locally native plants for a selected strip, without ranking."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [PLANT_RECOMMENDATIONS_RESPONSE_EXAMPLE]},
    )

    strip_id: str = Field(min_length=1)
    location: PlantLocation
    source_total: int = Field(ge=0, description="Native taxon count before screening.")
    offset: int = Field(ge=0, description="Starting offset in the source catalogue.")
    next_offset: int | None = Field(
        ge=0, description="Next source offset, or null when all taxa were examined."
    )
    omissions: PlantOmissions
    recommendations: list[PlantRecommendation] = Field(
        description="Eligible plants ordered alphabetically by scientific name."
    )


class ErrorCode(StrEnum):
    """Stable machine-readable API error codes."""

    INVALID_REQUEST = "invalid_request"
    SEARCH_AREA_TOO_LARGE = "search_area_too_large"
    NO_COVERAGE = "no_coverage"
    UPSTREAM_FAILURE = "upstream_failure"
    NOT_IMPLEMENTED = "not_implemented"


class ErrorDetail(ContractModel):
    """Machine-readable and human-readable error information."""

    code: ErrorCode
    message: str = Field(min_length=1)
    details: dict[str, ContractScalar] = Field(default_factory=dict)


class ErrorResponse(ContractModel):
    """Shared response envelope for all API errors."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                INVALID_REQUEST_ERROR_EXAMPLE,
                OVERSIZE_BOUNDS_ERROR_EXAMPLE,
                NO_COVERAGE_ERROR_EXAMPLE,
                UPSTREAM_FAILURE_ERROR_EXAMPLE,
                PLANT_NO_COVERAGE_ERROR_EXAMPLE,
            ]
        },
    )

    error: ErrorDetail


@dataclass(frozen=True, slots=True)
class SearchAreaMeasurements:
    """Projected dimensions used to enforce the accepted search-area cap."""

    width_m: float
    height_m: float
    area_m2: float
    projected_crs: str


class SearchAreaTooLargeError(ValueError):
    """Raised when a bounding box exceeds the accepted search-area cap."""

    def __init__(self, measurements: SearchAreaMeasurements) -> None:
        self.measurements = measurements
        super().__init__(
            "Bounding box exceeds the 500 metre side or 250000 square metre "
            "search-area limit."
        )


def measure_search_area(bbox: BoundingBox) -> SearchAreaMeasurements:
    """Project bounds locally and return their width, height, and rectangular area.

    The calculation uses a local equidistant cylindrical projected coordinate
    system. Its central longitude and latitude of true scale are the bounding-box
    midpoint; the source coordinates are EPSG:4326 and the spherical radius is the
    WGS84 semi-major axis. This avoids treating angular degrees as metres while
    requiring no geospatial service or dependency for contract validation.
    """
    center_longitude = (bbox.west + bbox.east) / 2.0
    center_latitude = (bbox.south + bbox.north) / 2.0
    width_m = (
        WGS84_SPHERE_RADIUS_M
        * radians(bbox.east - bbox.west)
        * cos(radians(center_latitude))
    )
    height_m = WGS84_SPHERE_RADIUS_M * radians(bbox.north - bbox.south)
    projected_crs = (
        "+proj=eqc "
        f"+lat_ts={center_latitude:.8f} +lon_0={center_longitude:.8f} "
        f"+R={WGS84_SPHERE_RADIUS_M:.1f} +units=m +no_defs"
    )
    return SearchAreaMeasurements(
        width_m=width_m,
        height_m=height_m,
        area_m2=width_m * height_m,
        projected_crs=projected_crs,
    )


def enforce_search_area_cap(bbox: BoundingBox) -> SearchAreaMeasurements:
    """Return projected measurements or reject bounds that exceed D-008."""
    measurements = measure_search_area(bbox)
    longer_side_m = max(measurements.width_m, measurements.height_m)
    side_exceeds_cap = longer_side_m > MAX_SEARCH_SIDE_M and not isclose(
        longer_side_m,
        MAX_SEARCH_SIDE_M,
        rel_tol=0.0,
        abs_tol=_SIDE_COMPARISON_TOLERANCE_M,
    )
    area_exceeds_cap = measurements.area_m2 > MAX_SEARCH_AREA_M2 and not isclose(
        measurements.area_m2,
        MAX_SEARCH_AREA_M2,
        rel_tol=0.0,
        abs_tol=_AREA_COMPARISON_TOLERANCE_M2,
    )
    if side_exceeds_cap or area_exceeds_cap:
        raise SearchAreaTooLargeError(measurements)
    return measurements
