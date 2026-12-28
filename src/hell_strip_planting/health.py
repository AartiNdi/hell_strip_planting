"""FastAPI application and API routes."""

from functools import lru_cache
from typing import Annotated, Any

from fastapi import Body, Depends, FastAPI, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import RequestResponseEndpoint

from hell_strip_planting.contracts import (
    AREA_SEARCH_REQUEST_EXAMPLE,
    AREA_SEARCH_RESPONSE_EXAMPLE,
    HEALTH_RESPONSE_EXAMPLE,
    IMAGERY_SEARCH_RESPONSE_EXAMPLE,
    INVALID_REQUEST_ERROR_EXAMPLE,
    MAX_SEARCH_AREA_M2,
    MAX_SEARCH_SIDE_M,
    NO_COVERAGE_ERROR_EXAMPLE,
    OVERSIZE_BOUNDS_ERROR_EXAMPLE,
    PLANT_NO_COVERAGE_ERROR_EXAMPLE,
    PLANT_RECOMMENDATIONS_RESPONSE_EXAMPLE,
    SEARCH_AREA_CRS_DESCRIPTION,
    UPSTREAM_FAILURE_ERROR_EXAMPLE,
    AreaSearchRequest,
    AreaSearchResponse,
    ContractScalar,
    ErrorCode,
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    ImagerySearchResponse,
    PlantRecommendationsResponse,
    PolygonGeometry,
    SearchAreaTooLargeError,
)
from hell_strip_planting.detection import (
    DetectionInputError,
    Detector,
    RasterHeuristicDetector,
)
from hell_strip_planting.imagery import (
    ImageryClipError,
    ImageryResult,
    ImageryService,
    ImagerySigningError,
    ImageryUpstreamError,
    NoImageryCoverageError,
    PlanetaryComputerNaipCatalog,
    RasterioClipper,
)
from hell_strip_planting.imagery.preview import (
    ImageryPreviewError,
    build_imagery_preview,
)
from hell_strip_planting.plants.http import (
    CachedHttp,
    PlantCoverageError,
    PlantUpstreamError,
)
from hell_strip_planting.plants.invasive import (
    TexasDepartmentOfAgriculture,
    TexasInvasiveSpeciesInstitute,
)
from hell_strip_planting.plants.providers import CensusGeocoder, RootfastClient
from hell_strip_planting.plants.service import (
    DEFAULT_PLANT_PAGE_SIZE,
    MAX_PLANT_PAGE_SIZE,
    PlantRecommendationService,
)

app = FastAPI(
    title="Hell Strip Identifier",
    description=(
        "Contract-first API for bounded hell-strip searches and native-plant "
        "recommendations. Detection GeoJSON uses EPSG:4326 longitude/latitude "
        "coordinates."
    ),
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost"],
    www_redirect=False,
)


@app.middleware("http")
async def prevent_search_caching(
    request: Request, call_next: RequestResponseEndpoint
) -> Response:
    """Keep location-sensitive API responses out of HTTP caches."""
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


class _ApiContractError(Exception):
    """Internal exception mapped to the public shared error envelope."""

    def __init__(
        self,
        *,
        status_code: int,
        code: ErrorCode,
        message: str,
        details: dict[str, ContractScalar] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(message)


def _error_response_body(
    code: ErrorCode,
    message: str,
    details: dict[str, ContractScalar] | None = None,
) -> dict[str, Any]:
    """Serialize the shared public error envelope for a JSON response."""
    response = ErrorResponse(
        error=ErrorDetail(code=code, message=message, details=details or {})
    )
    return response.model_dump(mode="json")


def _error_response_documentation(
    description: str, examples: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    """Build one OpenAPI response entry using the shared error model."""
    return {
        "model": ErrorResponse,
        "description": description,
        "content": {"application/json": {"examples": examples}},
    }


CLIENT_ERROR_RESPONSE = _error_response_documentation(
    "The request is invalid or its bounding box exceeds the accepted search cap.",
    {
        "invalid_request": {
            "summary": "Invalid request",
            "value": INVALID_REQUEST_ERROR_EXAMPLE,
        },
        "search_area_too_large": {
            "summary": "Oversize bounding box",
            "value": OVERSIZE_BOUNDS_ERROR_EXAMPLE,
        },
    },
)
INVALID_REQUEST_RESPONSE = _error_response_documentation(
    "The request is invalid.",
    {
        "invalid_request": {
            "summary": "Invalid request",
            "value": INVALID_REQUEST_ERROR_EXAMPLE,
        }
    },
)
NO_COVERAGE_RESPONSE = _error_response_documentation(
    "No suitable imagery covers the requested bounds.",
    {
        "no_coverage": {
            "summary": "No imagery coverage",
            "value": NO_COVERAGE_ERROR_EXAMPLE,
        }
    },
)
UPSTREAM_FAILURE_RESPONSE = _error_response_documentation(
    "An upstream service failed while completing the request.",
    {
        "upstream_failure": {
            "summary": "Upstream service failure",
            "value": UPSTREAM_FAILURE_ERROR_EXAMPLE,
        }
    },
)
PLANT_NO_COVERAGE_RESPONSE = _error_response_documentation(
    "The location is outside the supported plant recommendation coverage.",
    {
        "no_coverage": {
            "summary": "Plant coverage unavailable",
            "value": PLANT_NO_COVERAGE_ERROR_EXAMPLE,
        }
    },
)


@app.exception_handler(RequestValidationError)
async def handle_request_validation_error(
    _request: Request, _error: RequestValidationError
) -> JSONResponse:
    """Normalize FastAPI request validation failures to the shared error shape."""
    return JSONResponse(
        status_code=422,
        content=_error_response_body(
            ErrorCode.INVALID_REQUEST, "Request validation failed."
        ),
    )


@app.exception_handler(SearchAreaTooLargeError)
async def handle_oversize_search_area(
    _request: Request, error: SearchAreaTooLargeError
) -> JSONResponse:
    """Return a stable error with the projected measurements used by D-008."""
    measurements = error.measurements
    return JSONResponse(
        status_code=422,
        content=_error_response_body(
            ErrorCode.SEARCH_AREA_TOO_LARGE,
            str(error),
            {
                "max_side_m": MAX_SEARCH_SIDE_M,
                "max_area_m2": MAX_SEARCH_AREA_M2,
                "measured_width_m": round(measurements.width_m, 3),
                "measured_height_m": round(measurements.height_m, 3),
                "measured_area_m2": round(measurements.area_m2, 3),
                "projected_crs": measurements.projected_crs,
                "projection_description": SEARCH_AREA_CRS_DESCRIPTION,
            },
        ),
    )


@app.exception_handler(_ApiContractError)
async def handle_api_contract_error(
    _request: Request, error: _ApiContractError
) -> JSONResponse:
    """Return a service failure in the shared public error shape."""
    return JSONResponse(
        status_code=error.status_code,
        content=_error_response_body(error.code, error.message, error.details),
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Check application health",
    responses={
        200: {
            "description": "The application is available.",
            "content": {"application/json": {"example": HEALTH_RESPONSE_EXAMPLE}},
        }
    },
)
def get_health() -> HealthResponse:
    """Return the stable application health response."""
    return HealthResponse()


def get_imagery_service() -> ImageryService:
    """Build the live NAIP service without opening the catalog yet."""
    return ImageryService(
        catalog=PlanetaryComputerNaipCatalog(),
        clipper=RasterioClipper(),
    )


def get_detector() -> Detector:
    """Build the replaceable raster-only baseline detector."""
    return RasterHeuristicDetector()


@lru_cache(maxsize=1)
def get_plant_service() -> PlantRecommendationService:
    """Build the replaceable plant service with a shared in-process HTTP cache."""
    http = CachedHttp()
    return PlantRecommendationService(
        county_resolver=CensusGeocoder(http),
        plant_provider=RootfastClient(http),
        regulatory_source=TexasDepartmentOfAgriculture(http),
        ecological_source=TexasInvasiveSpeciesInstitute(http),
    )


def _fetch_imagery(
    service: ImageryService, request: AreaSearchRequest
) -> ImageryResult:
    """Fetch bounded imagery and normalize provider failures for API routes."""
    try:
        return service.fetch(request.bbox, request.year)
    except NoImageryCoverageError as error:
        raise _ApiContractError(
            status_code=404,
            code=ErrorCode.NO_COVERAGE,
            message=str(error),
        ) from error
    except ImagerySigningError as error:
        raise _ApiContractError(
            status_code=502,
            code=ErrorCode.UPSTREAM_FAILURE,
            message="An upstream service could not complete the request.",
            details={"stage": "signing"},
        ) from error
    except ImageryUpstreamError as error:
        raise _ApiContractError(
            status_code=502,
            code=ErrorCode.UPSTREAM_FAILURE,
            message="An upstream service could not complete the request.",
            details={"stage": "catalog"},
        ) from error
    except ImageryClipError as error:
        raise _ApiContractError(
            status_code=502,
            code=ErrorCode.UPSTREAM_FAILURE,
            message="An upstream service could not complete the request.",
            details={"stage": "clipping"},
        ) from error


@app.post(
    "/api/imagery/search",
    response_model=ImagerySearchResponse,
    summary="Find and clip NAIP imagery for a bounded area",
    description=(
        "Enforces the accepted search-area cap, selects recent NAIP coverage, "
        "signs the chosen asset internally, and reads only the requested raster "
        "window. Signed asset URLs are never returned."
    ),
    responses={
        200: {
            "description": "Safe metadata for the selected clipped image.",
            "content": {
                "application/json": {"example": IMAGERY_SEARCH_RESPONSE_EXAMPLE}
            },
        },
        404: NO_COVERAGE_RESPONSE,
        422: CLIENT_ERROR_RESPONSE,
        502: UPSTREAM_FAILURE_RESPONSE,
    },
)
def search_imagery(
    request: Annotated[
        AreaSearchRequest,
        Body(
            openapi_examples={
                "bounded_area": {
                    "summary": "A small bounded imagery search",
                    "value": AREA_SEARCH_REQUEST_EXAMPLE,
                }
            }
        ),
    ],
    service: Annotated[ImageryService, Depends(get_imagery_service)],
) -> ImagerySearchResponse:
    """Return safe metadata after bounded imagery selection and clipping."""
    result = _fetch_imagery(service, request)

    bbox = request.bbox
    footprint = PolygonGeometry(
        coordinates=[
            [
                (bbox.west, bbox.south),
                (bbox.east, bbox.south),
                (bbox.east, bbox.north),
                (bbox.west, bbox.north),
                (bbox.west, bbox.south),
            ]
        ]
    )
    return ImagerySearchResponse(
        item_id=result.item.item_id,
        acquired_at=result.item.acquired_at,
        footprint=footprint,
        source_crs=result.image.crs,
        width_px=result.image.width_px,
        height_px=result.image.height_px,
        band_order=list(result.image.band_order),
    )


@app.post(
    "/api/areas/search",
    response_model=AreaSearchResponse,
    response_model_exclude_none=True,
    summary="Search a bounded area for candidate hell strips",
    description=(
        "Validates EPSG:4326 bounds and enforces the accepted search-area cap in "
        "the documented local projected CRS before imagery work, then applies the "
        "raster-only baseline detector. Candidate geometry is returned in "
        "EPSG:4326; confidence is a heuristic, not a calibrated probability. "
        "The optional include_preview query parameter returns a georeferenced "
        "RGB PNG from the same clipped raster."
    ),
    responses={
        200: {
            "description": "Candidate strips as GeoJSON in EPSG:4326.",
            "content": {
                "application/json": {
                    "examples": {
                        "candidate_strips": {
                            "summary": "Representative detection result",
                            "value": AREA_SEARCH_RESPONSE_EXAMPLE,
                        }
                    }
                }
            },
        },
        404: NO_COVERAGE_RESPONSE,
        422: CLIENT_ERROR_RESPONSE,
        502: UPSTREAM_FAILURE_RESPONSE,
    },
)
def search_area(
    request: Annotated[
        AreaSearchRequest,
        Body(
            openapi_examples={
                "bounded_area": {
                    "summary": "A small bounded search",
                    "value": AREA_SEARCH_REQUEST_EXAMPLE,
                }
            }
        ),
    ],
    imagery_service: Annotated[ImageryService, Depends(get_imagery_service)],
    detector: Annotated[Detector, Depends(get_detector)],
    include_preview: bool = False,
) -> AreaSearchResponse:
    """Return raster-only candidate polygons for a bounded area."""
    result = _fetch_imagery(imagery_service, request)
    try:
        candidates = detector.detect(result.image)
    except DetectionInputError as error:
        raise _ApiContractError(
            status_code=502,
            code=ErrorCode.UPSTREAM_FAILURE,
            message="The selected imagery could not be processed for detection.",
            details={"stage": "detection"},
        ) from error
    if include_preview:
        try:
            candidates.preview = build_imagery_preview(result)
        except ImageryPreviewError as error:
            raise _ApiContractError(
                status_code=502,
                code=ErrorCode.UPSTREAM_FAILURE,
                message="The selected imagery preview could not be generated.",
                details={"stage": "preview"},
            ) from error
    return candidates


@app.get(
    "/api/strips/{strip_id}/plants",
    response_model=PlantRecommendationsResponse,
    summary="Recommend plants for a selected candidate strip",
    description=(
        "Resolves a selected location to a Texas county and screens locally native "
        "taxa against both accepted invasive plant lists. Results are alphabetical, "
        "with available attributes and provenance. The offset and limit apply to "
        "native taxa examined before eligibility screening."
    ),
    responses={
        200: {
            "description": "Eligible native plants, location, attributes and provenance.",
            "content": {
                "application/json": {
                    "examples": {
                        "recommendations": {
                            "summary": "Representative recommendation result",
                            "value": PLANT_RECOMMENDATIONS_RESPONSE_EXAMPLE,
                        }
                    }
                }
            },
        },
        422: INVALID_REQUEST_RESPONSE,
        404: PLANT_NO_COVERAGE_RESPONSE,
        502: UPSTREAM_FAILURE_RESPONSE,
    },
)
def get_plant_recommendations(
    strip_id: Annotated[
        str,
        Path(
            min_length=1,
            description="Identifier of the selected candidate in the client search result.",
        ),
    ],
    longitude: Annotated[
        float,
        Query(
            ge=-180, le=180, description="EPSG:4326 longitude of the selected location."
        ),
    ],
    latitude: Annotated[
        float,
        Query(
            ge=-90, le=90, description="EPSG:4326 latitude of the selected location."
        ),
    ],
    service: Annotated[PlantRecommendationService, Depends(get_plant_service)],
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[
        int, Query(ge=1, le=MAX_PLANT_PAGE_SIZE)
    ] = DEFAULT_PLANT_PAGE_SIZE,
) -> PlantRecommendationsResponse:
    """Return eligible plants for explicit coordinates, independent of search IDs."""
    try:
        return service.recommend(strip_id, longitude, latitude, offset, limit)
    except PlantCoverageError as error:
        raise _ApiContractError(
            status_code=404, code=ErrorCode.NO_COVERAGE, message=str(error)
        ) from error
    except PlantUpstreamError as error:
        raise _ApiContractError(
            status_code=502,
            code=ErrorCode.UPSTREAM_FAILURE,
            message="A plant-data source could not complete the required checks.",
            details={
                "stage": error.stage,
                **({"reason": error.reason} if error.reason else {}),
            },
        ) from error
