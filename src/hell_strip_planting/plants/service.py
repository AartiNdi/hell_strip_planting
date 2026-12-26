"""Location-based plant recommendations with conservative eligibility checks."""

from hell_strip_planting.contracts import (
    PlantAttributes,
    PlantLocation,
    PlantOmissions,
    PlantProvenance,
    PlantRecommendation,
    PlantRecommendationsResponse,
)
from hell_strip_planting.plants.http import PlantCoverageError
from hell_strip_planting.plants.invasive import InvasiveList, InvasiveSource, taxon_key
from hell_strip_planting.plants.providers import (
    CountyResolver,
    PlantDataProvider,
    PlantDetail,
)

DEFAULT_PLANT_PAGE_SIZE = 10
MAX_PLANT_PAGE_SIZE = 20


def _attributes(detail: PlantDetail) -> PlantAttributes:
    """Map available USDA characteristics to descriptive API fields."""
    characteristics = detail.characteristics
    attributes = PlantAttributes(growth_habits=detail.growth_habits or None)
    if characteristics is not None:
        height_ft = characteristics.height_mature_ft
        if height_ft is not None and height_ft > 0:
            attributes.mature_height_m = height_ft * 0.3048
        attributes.shade_tolerance = characteristics.shade_tolerance or None
        attributes.drought_tolerance = characteristics.drought_tolerance or None
        attributes.growth_form = characteristics.growth_form or None
    # USDA growth form and spread rate do not establish mature width or pollinator value.
    return attributes


def _list_provenance(source: InvasiveList) -> PlantProvenance:
    return PlantProvenance(
        source_name=source.source_name,
        source_record_id=source.revision,
        source_url=source.source_url,
        outcome="not_listed",
    )


class PlantRecommendationService:
    """Screen one bounded page of county-native taxa, without suitability scoring."""

    def __init__(
        self,
        county_resolver: CountyResolver,
        plant_provider: PlantDataProvider,
        regulatory_source: InvasiveSource,
        ecological_source: InvasiveSource,
    ) -> None:
        self._counties = county_resolver
        self._plants = plant_provider
        self._regulatory = regulatory_source
        self._ecological = ecological_source

    def recommend(
        self,
        strip_id: str,
        longitude: float,
        latitude: float,
        offset: int,
        limit: int,
    ) -> PlantRecommendationsResponse:
        """Return a screened page and an offset for additional native taxa."""
        if offset < 0 or not 1 <= limit <= MAX_PLANT_PAGE_SIZE:
            raise ValueError("Plant page bounds are invalid.")
        county = self._counties.resolve(longitude, latitude)
        if county is None:
            raise PlantCoverageError(
                "The selected location could not be assigned to a county."
            )
        if not county.fips.startswith("48"):
            raise PlantCoverageError(
                "Plant recommendations currently cover Texas counties only."
            )

        # Both lists must be available and valid before any plant can pass screening.
        invasive_lists = (self._regulatory.load(), self._ecological.load())
        page = self._plants.native_page(county.fips, offset, limit)
        zone = self._plants.hardiness_zone(county.fips)
        omissions = PlantOmissions()
        recommendations: list[PlantRecommendation] = []

        for taxon in page.plants:
            if taxon.nativity != "Native":
                omissions.native_status += 1
                continue

            detail = self._plants.detail(taxon.usda_symbol)
            county_statuses = {
                (entry.state_code, entry.nativity)
                for entry in detail.counties
                if entry.county_fips == county.fips
            }
            if county_statuses != {("TX", "Native")}:
                omissions.native_status += 1
                continue

            synonyms = self._plants.synonyms(taxon.usda_symbol)
            if synonyms.accepted.usda_symbol != detail.plant.usda_symbol:
                omissions.identity += 1
                continue
            names = [
                taxon.scientific_name,
                detail.plant.scientific_name,
                synonyms.accepted.scientific_name,
                *(synonym.scientific_name for synonym in synonyms.synonyms),
            ]
            keys = [taxon_key(name) for name in names]
            if any(key is None or key[1] is None for key in keys):
                omissions.identity += 1
                continue
            if any(
                source.contains(key)
                for source in invasive_lists
                for key in keys
                if key is not None
            ):
                omissions.invasive_status += 1
                continue

            attributes = _attributes(detail)
            recommendations.append(
                PlantRecommendation(
                    common_name=detail.plant.common_name or taxon.common_name or None,
                    # Preserve the county catalogue name so pagination follows its sort order.
                    scientific_name=taxon.scientific_name,
                    attributes=attributes,
                    missing_attributes=[
                        name
                        for name, value in attributes.model_dump().items()
                        if value is None
                    ],
                    provenance=[
                        *self._plants.plant_provenance(taxon.usda_symbol),
                        *(_list_provenance(source) for source in invasive_lists),
                    ],
                )
            )

        recommendations.sort(key=lambda plant: plant.scientific_name.casefold())
        return PlantRecommendationsResponse(
            strip_id=strip_id,
            location=PlantLocation(
                county_fips=county.fips,
                county_name=county.name,
                hardiness_zone=zone,
                provenance=[
                    county.provenance,
                    self._plants.hardiness_provenance(county.fips, zone),
                ],
            ),
            source_total=page.total,
            offset=offset,
            next_offset=offset + page.count if page.paging.has_more else None,
            omissions=omissions,
            recommendations=recommendations,
        )
