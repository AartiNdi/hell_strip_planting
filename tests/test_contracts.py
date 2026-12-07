from copy import deepcopy
from math import degrees

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from hell_strip_planting.contracts import (
    AREA_SEARCH_NOT_IMPLEMENTED_ERROR_EXAMPLE,
    AREA_SEARCH_REQUEST_EXAMPLE,
    AREA_SEARCH_RESPONSE_EXAMPLE,
    HEALTH_RESPONSE_EXAMPLE,
    IMAGERY_SEARCH_RESPONSE_EXAMPLE,
    INVALID_REQUEST_ERROR_EXAMPLE,
    NO_COVERAGE_ERROR_EXAMPLE,
    OVERSIZE_BOUNDS_ERROR_EXAMPLE,
    PLANT_RECOMMENDATIONS_NOT_IMPLEMENTED_ERROR_EXAMPLE,
    PLANT_RECOMMENDATIONS_RESPONSE_EXAMPLE,
    UPSTREAM_FAILURE_ERROR_EXAMPLE,
    WGS84_SPHERE_RADIUS_M,
    AreaSearchRequest,
    AreaSearchResponse,
    BoundingBox,
    ErrorResponse,
    HealthResponse,
    HellStripProperties,
    ImagerySearchResponse,
    PlantRecommendationsResponse,
    SearchAreaTooLargeError,
    enforce_search_area_cap,
)
from hell_strip_planting.health import app

client = TestClient(app)


def test_valid_area_search_stops_at_service_boundary() -> None:
    response = client.post("/api/areas/search", json=AREA_SEARCH_REQUEST_EXAMPLE)

    assert response.status_code == 501
    assert response.json() == AREA_SEARCH_NOT_IMPLEMENTED_ERROR_EXAMPLE


@pytest.mark.parametrize(
    "payload",
    [
        {"bbox": [-95.41, 30.21, -95.41, 30.22]},
        {"bbox": [-95.41, 30.22, -95.40, 30.21]},
        {"bbox": [-181.0, 30.21, -95.40, 30.22]},
        {"bbox": [-95.41, 30.21, -95.40]},
        {"bbox": [-95.41, 30.21, -95.40, 30.22], "unexpected": True},
    ],
)
def test_invalid_area_search_uses_shared_error(payload: dict[str, object]) -> None:
    response = client.post("/api/areas/search", json=payload)

    assert response.status_code == 422
    assert response.json() == INVALID_REQUEST_ERROR_EXAMPLE


def test_oversize_area_is_rejected_before_service_boundary() -> None:
    response = client.post(
        "/api/areas/search",
        json={"bbox": [-95.42, 30.21, -95.40, 30.22]},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "search_area_too_large"
    assert body["error"]["message"] == (
        "Bounding box exceeds the 500 metre side or 250000 square metre "
        "search-area limit."
    )
    assert body["error"]["details"]["measured_width_m"] > 500
    assert body["error"]["details"]["projected_crs"].startswith("+proj=eqc ")


def test_small_area_measurement_is_under_the_accepted_cap() -> None:
    request = AreaSearchRequest.model_validate(AREA_SEARCH_REQUEST_EXAMPLE)

    measurements = enforce_search_area_cap(request.bbox)

    assert measurements.width_m < 500
    assert measurements.height_m < 500
    assert measurements.area_m2 < 250_000


def test_search_area_exactly_at_cap_is_allowed() -> None:
    half_span_degrees = degrees(250.0 / WGS84_SPHERE_RADIUS_M)
    bbox = BoundingBox.model_validate(
        [
            -half_span_degrees,
            -half_span_degrees,
            half_span_degrees,
            half_span_degrees,
        ]
    )

    measurements = enforce_search_area_cap(bbox)

    assert measurements.width_m == pytest.approx(500.0)
    assert measurements.height_m == pytest.approx(500.0)
    assert measurements.area_m2 == pytest.approx(250_000.0)


def test_search_area_just_over_cap_is_rejected() -> None:
    half_span_degrees = degrees(250.005 / WGS84_SPHERE_RADIUS_M)
    bbox = BoundingBox.model_validate(
        [
            -half_span_degrees,
            -half_span_degrees,
            half_span_degrees,
            half_span_degrees,
        ]
    )

    with pytest.raises(SearchAreaTooLargeError):
        enforce_search_area_cap(bbox)


def test_plant_recommendations_stop_at_service_boundary() -> None:
    response = client.get("/api/strips/strip-001/plants")

    assert response.status_code == 501
    assert response.json() == PLANT_RECOMMENDATIONS_NOT_IMPLEMENTED_ERROR_EXAMPLE


def test_published_examples_validate_against_contract_models() -> None:
    assert HealthResponse.model_validate(HEALTH_RESPONSE_EXAMPLE).status == "ok"
    AreaSearchRequest.model_validate(AREA_SEARCH_REQUEST_EXAMPLE)
    AreaSearchResponse.model_validate(AREA_SEARCH_RESPONSE_EXAMPLE)
    ImagerySearchResponse.model_validate(IMAGERY_SEARCH_RESPONSE_EXAMPLE)
    PlantRecommendationsResponse.model_validate(PLANT_RECOMMENDATIONS_RESPONSE_EXAMPLE)
    for example in (
        INVALID_REQUEST_ERROR_EXAMPLE,
        OVERSIZE_BOUNDS_ERROR_EXAMPLE,
        NO_COVERAGE_ERROR_EXAMPLE,
        UPSTREAM_FAILURE_ERROR_EXAMPLE,
        AREA_SEARCH_NOT_IMPLEMENTED_ERROR_EXAMPLE,
        PLANT_RECOMMENDATIONS_NOT_IMPLEMENTED_ERROR_EXAMPLE,
    ):
        ErrorResponse.model_validate(example)


def test_detection_contract_rejects_out_of_range_confidence() -> None:
    properties = deepcopy(AREA_SEARCH_RESPONSE_EXAMPLE["features"][0]["properties"])
    properties["confidence"] = 1.1

    with pytest.raises(ValidationError):
        HellStripProperties.model_validate(properties)


def test_detection_contract_rejects_non_finite_measurements() -> None:
    properties = deepcopy(AREA_SEARCH_RESPONSE_EXAMPLE["features"][0]["properties"])
    properties["area_m2"] = float("inf")

    with pytest.raises(ValidationError):
        HellStripProperties.model_validate(properties)


def test_openapi_publishes_contracts_and_checked_examples() -> None:
    schema = app.openapi()
    paths = schema["paths"]
    components = schema["components"]["schemas"]

    assert {
        "/health",
        "/api/areas/search",
        "/api/imagery/search",
        "/api/strips/{strip_id}/plants",
    } <= set(paths)
    assert {
        "HealthResponse",
        "AreaSearchRequest",
        "AreaSearchResponse",
        "HellStripFeature",
        "ImagerySearchResponse",
        "PlantRecommendationsResponse",
        "ErrorResponse",
    } <= set(components)

    search_operation = paths["/api/areas/search"]["post"]
    request_examples = search_operation["requestBody"]["content"]["application/json"][
        "examples"
    ]
    assert request_examples["bounded_area"]["value"] == AREA_SEARCH_REQUEST_EXAMPLE

    search_responses = search_operation["responses"]
    assert search_responses["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/AreaSearchResponse"
    }
    assert (
        search_responses["200"]["content"]["application/json"]["examples"][
            "candidate_strips"
        ]["value"]
        == AREA_SEARCH_RESPONSE_EXAMPLE
    )
    for status in ("404", "422", "501", "502"):
        assert search_responses[status]["content"]["application/json"]["schema"] == {
            "$ref": "#/components/schemas/ErrorResponse"
        }
    assert (
        search_responses["501"]["content"]["application/json"]["examples"][
            "not_implemented"
        ]["value"]
        == AREA_SEARCH_NOT_IMPLEMENTED_ERROR_EXAMPLE
    )

    imagery_operation = paths["/api/imagery/search"]["post"]
    assert imagery_operation["responses"]["200"]["content"]["application/json"][
        "schema"
    ] == {"$ref": "#/components/schemas/ImagerySearchResponse"}
    assert set(imagery_operation["responses"]) >= {"200", "404", "422", "502"}

    plant_response = paths["/api/strips/{strip_id}/plants"]["get"]["responses"]["200"][
        "content"
    ]["application/json"]
    assert plant_response["schema"] == {
        "$ref": "#/components/schemas/PlantRecommendationsResponse"
    }
    assert plant_response["examples"]["recommendations"]["value"] == (
        PLANT_RECOMMENDATIONS_RESPONSE_EXAMPLE
    )
    plant_error_responses = paths["/api/strips/{strip_id}/plants"]["get"]["responses"]
    assert set(
        plant_error_responses["422"]["content"]["application/json"]["examples"]
    ) == {"invalid_request"}
    assert (
        plant_error_responses["501"]["content"]["application/json"]["examples"][
            "not_implemented"
        ]["value"]
        == PLANT_RECOMMENDATIONS_NOT_IMPLEMENTED_ERROR_EXAMPLE
    )

    assert "EPSG:4326" in schema["info"]["description"]
    assert "crs" not in AREA_SEARCH_RESPONSE_EXAMPLE
