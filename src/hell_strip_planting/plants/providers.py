"""Typed county and plant-data adapters for the accepted public APIs."""

from typing import Literal, Protocol
from urllib.parse import quote, urlencode

from pydantic import BaseModel, ConfigDict, Field, model_validator

from hell_strip_planting.contracts import PlantProvenance
from hell_strip_planting.plants.http import CachedHttp, PlantUpstreamError

CENSUS_URL = "https://geocoding.geo.census.gov/geocoder/geographies/coordinates"
ROOTFAST_URL = "https://api.rootfast.org/v1"


class County(BaseModel):
    """County identified by its five-digit Census code."""

    fips: str = Field(pattern=r"^\d{5}$")
    name: str = Field(min_length=1)
    provenance: PlantProvenance


class _CensusCounty(BaseModel):
    fips: str = Field(alias="GEOID", pattern=r"^\d{5}$")
    name: str = Field(alias="NAME", min_length=1)


class _CensusGeographies(BaseModel):
    counties: list[_CensusCounty] = Field(alias="Counties", default_factory=list)


class _CensusResult(BaseModel):
    geographies: _CensusGeographies


class _CensusResponse(BaseModel):
    result: _CensusResult


class CountyResolver(Protocol):
    def resolve(self, longitude: float, latitude: float) -> County | None: ...


class CensusGeocoder:
    """Resolve EPSG:4326 coordinates using the Census county geography layer."""

    def __init__(self, http: CachedHttp) -> None:
        self._http = http

    def resolve(self, longitude: float, latitude: float) -> County | None:
        params = urlencode(
            {
                "x": longitude,
                "y": latitude,
                "benchmark": "Public_AR_Current",
                "vintage": "Current_Current",
                "layers": "Counties",
                "format": "json",
            }
        )
        response = self._http.get(
            f"{CENSUS_URL}?{params}",
            _CensusResponse.model_validate_json,
            "county_lookup",
        )
        counties = response.result.geographies.counties
        if len(counties) != 1:
            return None
        county = counties[0]
        return County(
            fips=county.fips,
            name=county.name,
            provenance=PlantProvenance(
                source_name="US Census Geocoder",
                source_record_id=county.fips,
                source_url=CENSUS_URL,
                outcome="county_resolved",
            ),
        )


class CountyRecord(BaseModel):
    county_fips: str = Field(pattern=r"^\d{5}$")
    state_code: str = Field(min_length=2, max_length=2)


class PlantTaxon(BaseModel):
    usda_symbol: str = Field(pattern=r"^[A-Z0-9]+$")
    scientific_name: str = Field(min_length=1)
    common_name: str | None = None


class NativeTaxon(PlantTaxon):
    nativity: str | None = None


class Paging(BaseModel):
    limit: int = Field(gt=0)
    offset: int = Field(ge=0)
    has_more: bool


class NativePlantPage(BaseModel):
    county: CountyRecord
    count: int = Field(ge=0)
    total: int = Field(ge=0)
    paging: Paging
    sort: Literal["sci"]
    plants: list[NativeTaxon]

    @model_validator(mode="after")
    def validate_page(self) -> NativePlantPage:
        if self.count != len(self.plants) or self.count > self.paging.limit:
            raise ValueError("Inconsistent plant page count.")
        end = self.paging.offset + self.count
        if (self.count and end > self.total) or self.paging.has_more != (
            end < self.total
        ):
            raise ValueError("Inconsistent plant page bounds.")
        if self.paging.has_more and not self.count:
            raise ValueError("Empty page while more results are reported.")
        return self


class CountyNativity(CountyRecord):
    nativity: str | None = None


class PlantCharacteristics(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    height_mature_ft: float | None = None
    shade_tolerance: str | None = None
    drought_tolerance: str | None = None
    growth_form: str | None = None


class PlantDetail(BaseModel):
    plant: PlantTaxon
    counties: list[CountyNativity]
    growth_habits: list[str] | None = None
    characteristics: PlantCharacteristics | None = None


class Synonym(BaseModel):
    scientific_name: str = Field(min_length=1)


class PlantSynonyms(BaseModel):
    accepted: PlantTaxon
    queried_symbol: str
    count: int = Field(ge=0)
    synonyms: list[Synonym]

    @model_validator(mode="after")
    def validate_count(self) -> PlantSynonyms:
        if self.count != len(self.synonyms):
            raise ValueError("Incomplete synonym response.")
        return self


class _HardinessZone(BaseModel):
    zone_code: str = Field(min_length=1)


class _CountyHardiness(BaseModel):
    county: CountyRecord
    zone: _HardinessZone | None


class PlantDataProvider(Protocol):
    def native_page(
        self, county_fips: str, offset: int, limit: int
    ) -> NativePlantPage: ...

    def detail(self, symbol: str) -> PlantDetail: ...

    def synonyms(self, symbol: str) -> PlantSynonyms: ...

    def hardiness_zone(self, county_fips: str) -> str | None: ...

    def plant_provenance(self, symbol: str) -> list[PlantProvenance]: ...

    def hardiness_provenance(
        self, county_fips: str, zone: str | None
    ) -> PlantProvenance: ...


class RootfastClient:
    """Fetch county nativity, plant attributes and names through Rootfast v1."""

    def __init__(self, http: CachedHttp) -> None:
        self._http = http

    def native_page(self, county_fips: str, offset: int, limit: int) -> NativePlantPage:
        params = urlencode(
            {"nativity": "Native", "sort": "sci", "offset": offset, "limit": limit}
        )

        def parse(data: bytes) -> NativePlantPage:
            page = NativePlantPage.model_validate_json(data)
            if (
                page.county.county_fips != county_fips
                or page.county.state_code != "TX"
                or page.paging.offset != offset
                or page.paging.limit != limit
            ):
                raise ValueError("Rootfast returned a different county or page.")
            return page

        return self._http.get(
            f"{ROOTFAST_URL}/counties/{county_fips}/plants?{params}",
            parse,
            "rootfast_county",
        )

    def detail(self, symbol: str) -> PlantDetail:
        return self._http.get(
            f"{ROOTFAST_URL}/plants/{quote(symbol, safe='')}",
            PlantDetail.model_validate_json,
            "rootfast_detail",
        )

    def synonyms(self, symbol: str) -> PlantSynonyms:
        def parse(data: bytes) -> PlantSynonyms:
            result = PlantSynonyms.model_validate_json(data)
            if result.queried_symbol != symbol:
                raise ValueError("Rootfast returned synonyms for a different taxon.")
            return result

        return self._http.get(
            f"{ROOTFAST_URL}/plants/{quote(symbol, safe='')}/synonyms",
            parse,
            "rootfast_synonyms",
        )

    def hardiness_zone(self, county_fips: str) -> str | None:
        def parse(data: bytes) -> _CountyHardiness:
            result = _CountyHardiness.model_validate_json(data)
            if result.county.county_fips != county_fips:
                raise ValueError("Rootfast returned hardiness for a different county.")
            return result

        try:
            response = self._http.get(
                f"{ROOTFAST_URL}/hardiness/county/{county_fips}",
                parse,
                "rootfast_hardiness",
            )
        except PlantUpstreamError:
            # Hardiness is optional context and does not affect eligibility.
            return None
        return response.zone.zone_code if response.zone else None

    def plant_provenance(self, symbol: str) -> list[PlantProvenance]:
        detail_url = f"{ROOTFAST_URL}/plants/{quote(symbol, safe='')}"
        return [
            PlantProvenance(
                source_name="Rootfast (USDA PLANTS)",
                source_record_id=symbol,
                source_url=detail_url,
                outcome="county_native",
            ),
            PlantProvenance(
                source_name="Rootfast (USDA PLANTS)",
                source_record_id=symbol,
                source_url=f"{detail_url}/synonyms",
                outcome="synonyms_checked",
            ),
        ]

    def hardiness_provenance(
        self, county_fips: str, zone: str | None
    ) -> PlantProvenance:
        return PlantProvenance(
            source_name="Rootfast (USDA Plant Hardiness Zones)",
            source_record_id=county_fips,
            source_url=f"{ROOTFAST_URL}/hardiness/county/{county_fips}",
            outcome="county_centroid_zone" if zone else "unavailable",
        )
