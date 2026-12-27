import type { PlantProvenance, PlantRecommendation, PlantRecommendationsResponse } from "../api";

const location: PlantRecommendationsResponse["location"] = {
  county_fips: "48339",
  county_name: "Montgomery County",
  state_code: "TX",
  hardiness_zone: "9a",
  provenance: [
    {
      source_name: "US Census Geocoder", source_record_id: "48339",
      source_url: "https://geocoding.geo.census.gov/geocoder/geographies/coordinates",
      outcome: "county_resolved",
    },
    {
      source_name: "Rootfast (USDA Plant Hardiness Zones)", source_record_id: "48339",
      source_url: "https://api.rootfast.org/v1/hardiness/county/48339",
      outcome: "county_centroid_zone",
    },
  ],
};

function plantSources(symbol: string): PlantProvenance[] {
  return [
    {
      source_name: "Rootfast (USDA PLANTS)", source_record_id: symbol,
      source_url: `https://api.rootfast.org/v1/plants/${symbol}`, outcome: "county_native",
    },
    {
      source_name: "Rootfast (USDA PLANTS)", source_record_id: symbol,
      source_url: `https://api.rootfast.org/v1/plants/${symbol}/synonyms`, outcome: "synonyms_checked",
    },
    {
      source_name: "Texas Department of Agriculture", source_record_id: "fixture-tda-revision",
      source_url: "https://texasagriculture.gov/Regulatory-Programs/Plant-Quality/Noxious-and-Invasive-Plants",
      outcome: "not_listed",
    },
    {
      source_name: "Texas Invasive Species Institute", source_record_id: "fixture-tisi-revision",
      source_url: "https://tsusinvasives.org/database/invasive-plants.html", outcome: "not_listed",
    },
  ];
}

const prairieAcacia: PlantRecommendation = {
  common_name: "prairie acacia",
  scientific_name: "Acaciella angustissima (Mill.) Britton & Rose",
  native_status: "native", invasive_status: "not_listed_in_checked_sources",
  attributes: {
    mature_height_m: null, shade_tolerance: null, drought_tolerance: null,
    growth_habits: ["Forb/herb", "Subshrub"], growth_form: null,
    mature_width_m: null, pollinator_value: null,
  },
  missing_attributes: ["mature_height_m", "shade_tolerance", "drought_tolerance", "growth_form", "mature_width_m", "pollinator_value"],
  provenance: plantSources("ACAN11"),
};

const winterBentgrass: PlantRecommendation = {
  common_name: "winter bentgrass",
  scientific_name: "Agrostis hyemalis (Walter) Britton, Sterns & Poggenb.",
  native_status: "native", invasive_status: "not_listed_in_checked_sources",
  attributes: {
    mature_height_m: 1.0668, shade_tolerance: "Medium", drought_tolerance: "Low",
    growth_habits: ["Graminoid"], growth_form: "Bunch",
    mature_width_m: null, pollinator_value: null,
  },
  missing_attributes: ["mature_width_m", "pollinator_value"],
  provenance: plantSources("AGHY"),
};

const meadowGarlic: PlantRecommendation = {
  ...prairieAcacia,
  common_name: "meadow garlic",
  scientific_name: "Allium canadense L.",
  attributes: { ...prairieAcacia.attributes, growth_habits: ["Forb/herb"] },
  provenance: plantSources("ALCA3"),
};

export const plantFirstPage: PlantRecommendationsResponse = {
  strip_id: "strip-001", location, source_total: 22, offset: 0, next_offset: 10,
  omissions: { native_status: 2, invasive_status: 4, identity: 2 },
  recommendations: [prairieAcacia, winterBentgrass],
};

export const plantEmptyPage: PlantRecommendationsResponse = {
  ...plantFirstPage, offset: 10, next_offset: 20,
  omissions: { native_status: 4, invasive_status: 4, identity: 2 },
  recommendations: [],
};

export const plantLastPage: PlantRecommendationsResponse = {
  ...plantFirstPage, offset: 20, next_offset: null,
  omissions: { native_status: 1, invasive_status: 0, identity: 0 },
  recommendations: [meadowGarlic],
};
