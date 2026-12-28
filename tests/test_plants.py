"""Fixture-based checks of the plant recommendation API and provider boundary."""

import json
from collections.abc import Iterator
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient

from hell_strip_planting.contracts import PlantRecommendationsResponse
from hell_strip_planting.health import app, get_plant_service
from hell_strip_planting.plants.http import CachedHttp, PlantUpstreamError
from hell_strip_planting.plants.invasive import (
    TDA_SOURCE,
    TDA_URL,
    TISI_SOURCE,
    TISI_URL,
    TexasDepartmentOfAgriculture,
    TexasInvasiveSpeciesInstitute,
)
from hell_strip_planting.plants.providers import (
    CENSUS_URL,
    CensusGeocoder,
    RootfastClient,
)
from hell_strip_planting.plants.service import PlantRecommendationService

PLANT_ENDPOINT = "/api/strips/strip-001/plants"
LOCATION = {"longitude": -95.411, "latitude": 30.217}
FIXTURE_PATH = Path(__file__).parent / "fixtures" / "plant_sources.json"
PDF_URL = "https://texasagriculture.gov/list.pdf"
PDF_BYTES = b"%PDF-1.4\nSynthetic regulatory fixture\n"


class FixtureTransport:
    """Serve documented response shapes without any network access."""

    def __init__(self) -> None:
        self.data: dict[str, Any] = json.loads(FIXTURE_PATH.read_text())
        self.calls: list[str] = []
        self.problem: str | None = None
        self.pdf = PDF_BYTES
        self.synonym_names: dict[str, list[str]] = {}
        self.synonym_identity: dict[str, str] = {}

    def add_taxon(
        self, symbol: str, name: str, nativity: str | None = "Native"
    ) -> None:
        plant = {"usda_symbol": symbol, "scientific_name": name, "common_name": None}
        self.data["county_page"]["plants"].append({**plant, "nativity": nativity})
        page = self.data["county_page"]
        page["count"] = len(page["plants"])
        page["total"] = page["count"]
        self.data["details"][symbol] = {
            "plant": plant,
            "growth_habits": None,
            "characteristics": None,
            "counties": [
                {"county_fips": "48339", "state_code": "TX", "nativity": "Native"}
            ],
        }

    def fetch(self, url: str) -> bytes:
        self.calls.append(url)
        if self.problem and self.problem in url:
            raise OSError("private provider error text")
        if url == TDA_URL:
            return self.data["tda_page"].encode()
        if url == PDF_URL:
            return self.pdf
        if url == TISI_URL:
            return self.data["tisi_page"].encode()
        parts = urlsplit(url)
        if url.startswith(CENSUS_URL):
            params = parse_qs(parts.query)
            assert params["layers"] == ["Counties"]
            assert params["benchmark"] == ["Public_AR_Current"]
            assert params["vintage"] == ["Current_Current"]
            return json.dumps(self.data["census"]).encode()
        if parts.path.startswith("/v1/counties/"):
            params = parse_qs(parts.query)
            assert params["nativity"] == ["Native"]
            assert params["sort"] == ["sci"]
            return json.dumps(self.data["county_page"]).encode()
        if parts.path.startswith("/v1/hardiness/county/"):
            return json.dumps(self.data["hardiness"]).encode()
        if parts.path.endswith("/synonyms"):
            symbol = parts.path.split("/")[-2]
            names = self.synonym_names.get(symbol, [])
            accepted = deepcopy(self.data["details"][symbol]["plant"])
            accepted["usda_symbol"] = self.synonym_identity.get(symbol, symbol)
            return json.dumps(
                {
                    "accepted": accepted,
                    "queried_symbol": symbol,
                    "count": len(names),
                    "synonyms": [{"scientific_name": name} for name in names],
                }
            ).encode()
        if parts.path.startswith("/v1/plants/"):
            return json.dumps(self.data["details"][parts.path.split("/")[-1]]).encode()
        raise AssertionError(f"Unexpected fixture request: {url}")


@pytest.fixture
def source() -> FixtureTransport:
    return FixtureTransport()


@pytest.fixture
def snapshot(tmp_path: Path) -> Path:
    path = tmp_path / "tda.json"
    path.write_text(
        json.dumps(
            {
                "source_url": PDF_URL,
                "sha256": sha256(PDF_BYTES).hexdigest(),
                "scientific_names": ["Triadica sebifera", "Salvinia spp."],
            }
        )
    )
    return path


@pytest.fixture
def plant_client(source: FixtureTransport, snapshot: Path) -> Iterator[TestClient]:
    http = CachedHttp(source.fetch)
    service = PlantRecommendationService(
        CensusGeocoder(http),
        RootfastClient(http),
        TexasDepartmentOfAgriculture(http, snapshot),
        TexasInvasiveSpeciesInstitute(http),
    )
    app.dependency_overrides[get_plant_service] = lambda: service
    try:
        with TestClient(app, base_url="http://127.0.0.1") as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_plant_service, None)


def test_api_returns_alphabetical_native_plants_with_attributes_and_provenance(
    plant_client: TestClient,
    source: FixtureTransport,
) -> None:
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    result = PlantRecommendationsResponse.model_validate(response.json())
    assert result.location.county_fips == "48339"
    assert result.location.hardiness_zone == "9a"
    assert result.location.provenance[0].source_name == "US Census Geocoder"
    assert result.source_total == 3
    assert result.next_offset is None
    assert [item.scientific_name.split()[0] for item in result.recommendations] == [
        "Acer",
        "Agrostis",
        "Allium",
    ]
    maple, grass, garlic = result.recommendations
    assert maple.attributes.mature_height_m == pytest.approx(20.7264)
    assert grass.attributes.mature_height_m == pytest.approx(1.0668)
    assert grass.attributes.growth_habits == ["Graminoid"]
    assert grass.attributes.shade_tolerance == "Medium"
    assert grass.attributes.drought_tolerance == "Low"
    assert grass.missing_attributes == ["mature_width_m", "pollinator_value"]
    assert garlic.attributes.mature_height_m is None
    assert "mature_height_m" in garlic.missing_attributes
    assert garlic.attributes.growth_habits == ["Forb/herb"]
    for plant in result.recommendations:
        assert plant.native_status == "native"
        assert plant.invasive_status == "not_listed_in_checked_sources"
        assert {entry.source_name for entry in plant.provenance} == {
            "Rootfast (USDA PLANTS)",
            TDA_SOURCE,
            TISI_SOURCE,
        }
        assert {entry.outcome for entry in plant.provenance} == {
            "county_native",
            "synonyms_checked",
            "not_listed",
        }
        assert all(entry.source_url for entry in plant.provenance)
        assert all(entry.source_record_id for entry in plant.provenance)
    assert "ranking_attributes" not in response.text
    assert "score" not in response.text
    lookup = next(url for url in source.calls if url.startswith(CENSUS_URL))
    assert parse_qs(urlsplit(lookup).query)["x"] == ["-95.411"]
    assert parse_qs(urlsplit(lookup).query)["y"] == ["30.217"]


def test_exclusions_use_both_lists_synonyms_genus_groups_and_confirmed_county_nativity(
    plant_client: TestClient,
    source: FixtureTransport,
) -> None:
    source.add_taxon("TDA1", "Triadica sebifera")
    source.add_taxon("TISI1", "Lantana camara")
    source.add_taxon("GENUS1", "Salvinia minima")
    source.add_taxon("SYN1", "Sapium sebiferum L.")
    source.synonym_names["SYN1"] = ["Triadica sebifera (L.) Small"]
    source.add_taxon("BOTH1", "Plantago major", "Both")
    source.add_taxon("NONE1", "Plantago rugelii")
    source.data["details"]["NONE1"]["counties"] = []
    source.add_taxon("ID1", "Carex texensis")
    source.synonym_identity["ID1"] = "DIFFERENT"
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 200
    result = PlantRecommendationsResponse.model_validate(response.json())
    assert len(result.recommendations) == 3
    assert result.omissions.native_status == 2
    assert result.omissions.invasive_status == 4
    assert result.omissions.identity == 1
    assert not any("/plants/BOTH1" in url for url in source.calls)


@pytest.mark.parametrize("native_status", [None, "Introduced", "Both"])
def test_detail_nativity_must_be_unambiguously_native(
    plant_client: TestClient,
    source: FixtureTransport,
    native_status: str | None,
) -> None:
    source.data["details"]["ACRU"]["counties"][0]["nativity"] = native_status
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 200
    assert response.json()["omissions"]["native_status"] == 1
    assert len(response.json()["recommendations"]) == 2


def test_conflicting_county_records_and_unresolved_taxon_identity_are_omitted(
    plant_client: TestClient,
    source: FixtureTransport,
) -> None:
    source.data["details"]["ACRU"]["counties"].append(
        {"county_fips": "48339", "state_code": "TX", "nativity": "Introduced"}
    )
    source.synonym_names["AGHY"] = ["Agrostis × hybrid"]
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 200
    result = PlantRecommendationsResponse.model_validate(response.json())
    assert result.omissions.native_status == 1
    assert result.omissions.identity == 1
    assert len(result.recommendations) == 1


def test_synonyms_and_genus_wide_entries_on_ecological_list_are_excluded(
    plant_client: TestClient,
    source: FixtureTransport,
) -> None:
    source.add_taxon("ECO1", "Lantana horrida")
    source.synonym_names["ECO1"] = ["Lantana camara L."]
    source.add_taxon("ECO2", "Tamarix ramosissima")
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 200
    assert response.json()["omissions"]["invasive_status"] == 2
    assert len(response.json()["recommendations"]) == 3


def test_empty_screened_page_can_have_more_native_taxa(
    plant_client: TestClient,
    source: FixtureTransport,
) -> None:
    page = source.data["county_page"]
    page["plants"] = page["plants"][:1]
    page["plants"][0]["nativity"] = None
    page.update(count=1, total=12, paging={"limit": 1, "offset": 5, "has_more": True})
    response = plant_client.get(
        PLANT_ENDPOINT, params={**LOCATION, "offset": 5, "limit": 1}
    )
    assert response.status_code == 200
    assert response.json()["recommendations"] == []
    assert response.json()["next_offset"] == 6
    assert response.json()["source_total"] == 12
    assert response.json()["omissions"]["native_status"] == 1


@pytest.mark.parametrize(
    "query",
    [
        {"longitude": -181, "latitude": 30},
        {"longitude": -95, "latitude": "nan"},
        {"longitude": -95, "latitude": 91},
        {**LOCATION, "offset": -1},
        {**LOCATION, "limit": 0},
        {**LOCATION, "limit": 21},
    ],
)
def test_invalid_location_or_pagination_stops_before_provider_access(
    plant_client: TestClient,
    source: FixtureTransport,
    query: dict[str, Any],
) -> None:
    assert plant_client.get(PLANT_ENDPOINT, params=query).status_code == 422
    assert source.calls == []


@pytest.mark.parametrize(
    "counties", [[], [{"GEOID": "06037", "NAME": "Los Angeles County"}]]
)
def test_uncovered_location_returns_shared_404(
    plant_client: TestClient,
    source: FixtureTransport,
    counties: list[dict[str, str]],
) -> None:
    source.data["census"]["result"]["geographies"]["Counties"] = counties
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "no_coverage"
    assert len(source.calls) == 1


@pytest.mark.parametrize(
    "problem,stage",
    [
        ("geocoding.geo.census.gov", "county_lookup"),
        ("texasagriculture.gov/list.pdf", "tda_list"),
        ("tsusinvasives.org", "tisi_list"),
        ("/counties/48339/plants", "rootfast_county"),
        ("/plants/ACRU/synonyms", "rootfast_synonyms"),
        ("/plants/ACRU", "rootfast_detail"),
    ],
)
def test_required_provider_failures_return_shared_502(
    plant_client: TestClient,
    source: FixtureTransport,
    problem: str,
    stage: str,
) -> None:
    source.problem = problem
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "upstream_failure"
    assert response.json()["error"]["details"]["stage"] == stage
    if stage == "tda_list":
        assert response.json()["error"]["details"]["reason"] == "pdf_unavailable"
    assert "private provider error text" not in response.text


def test_optional_hardiness_failure_preserves_eligible_plants(
    plant_client: TestClient,
    source: FixtureTransport,
) -> None:
    source.problem = "/hardiness/county/"
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 200
    assert response.json()["location"]["hardiness_zone"] is None
    assert response.json()["location"]["provenance"][-1]["outcome"] == "unavailable"
    assert len(response.json()["recommendations"]) == 3


def test_changed_regulatory_pdf_fails_closed(
    plant_client: TestClient, source: FixtureTransport
) -> None:
    source.pdf = b"%PDF-1.4\nA revised regulatory list\n"
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 502
    assert response.json()["error"]["details"]["stage"] == "tda_list"
    assert response.json()["error"]["details"]["reason"] == "pdf_changed_or_invalid"


def test_regulatory_list_link_must_remain_on_the_accepted_source(
    plant_client: TestClient,
    source: FixtureTransport,
) -> None:
    source.data["tda_page"] = (
        '<a href="https://example.com/list.pdf">Click Here to view the list</a>'
    )
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 502
    assert response.json()["error"]["details"]["stage"] == "tda_list"
    assert not any("example.com" in url for url in source.calls)


def test_incomplete_ecological_list_fails_closed(
    plant_client: TestClient, source: FixtureTransport
) -> None:
    source.data["tisi_page"] = (
        "<h2>Invasive Plants</h2><a href='plant'>Lantana (Lantana camara)</a>"
    )
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 502
    assert response.json()["error"]["details"]["stage"] == "tisi_list"


def test_inconsistent_county_page_fails_closed(
    plant_client: TestClient, source: FixtureTransport
) -> None:
    source.data["county_page"]["county"]["county_fips"] = "48001"
    response = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert response.status_code == 502
    assert response.json()["error"]["details"]["stage"] == "rootfast_county"


def test_repeated_requests_share_cache_without_repeating_source_fetches(
    plant_client: TestClient,
    source: FixtureTransport,
) -> None:
    first = plant_client.get(PLANT_ENDPOINT, params=LOCATION)
    assert first.status_code == 200
    calls = list(source.calls)
    second = plant_client.get("/api/strips/strip-002/plants", params=LOCATION)
    assert second.status_code == 200
    assert second.json()["strip_id"] == "strip-002"
    assert second.json()["recommendations"] == first.json()["recommendations"]
    assert source.calls == calls


def test_cache_refreshes_at_expiry_and_does_not_cache_failures() -> None:
    now = [0.0]
    responses = iter([b"1", b"bad", b"2"])
    calls: list[str] = []

    def fetch(url: str) -> bytes:
        calls.append(url)
        return next(responses)

    http = CachedHttp(fetch, ttl_seconds=5, clock=lambda: now[0])
    assert http.get("fixture", int, "test") == 1
    assert http.get("fixture", int, "test") == 1
    assert len(calls) == 1
    now[0] = 5
    with pytest.raises(PlantUpstreamError):
        http.get("fixture", int, "test")
    assert http.get("fixture", int, "test") == 2
    assert len(calls) == 3


def test_regulatory_link_encodes_spaces_and_unicode() -> None:
    from hell_strip_planting.plants.invasive import _tda_pdf_link

    link = '<a href="/Other Pests/4 TAC §19.300(a).pdf?ver=abc%3D">(Click Here to view the list)</a>'
    assert _tda_pdf_link(link.encode()) == (
        "https://texasagriculture.gov/Other%20Pests/4%20TAC%20%C2%A719.300%28a%29.pdf?ver=abc%3D"
    )
