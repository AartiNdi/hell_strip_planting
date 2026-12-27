export type BoundingBox = [number, number, number, number];

export interface PolygonGeometry {
  type: "Polygon";
  coordinates: [number, number][][];
}

export interface ImagerySearchRequest {
  bbox: BoundingBox;
  year?: number;
}

export interface ImagerySearchResponse {
  item_id: string;
  acquired_at: string;
  footprint: PolygonGeometry;
  source_crs: string;
  width_px: number;
  height_px: number;
  band_order: string[];
}

export interface StripCandidate {
  type: "Feature";
  id: string;
  geometry: PolygonGeometry;
  properties: {
    area_m2: number;
    estimated_width_m: number;
    confidence: number;
  };
}

export interface ImageryPreview {
  item_id: string;
  acquired_at: string;
  png_base64: string;
  width_px: number;
  height_px: number;
  coordinates: [[number, number], [number, number], [number, number], [number, number]];
}

export interface CandidateCollection {
  type: "FeatureCollection";
  features: StripCandidate[];
  preview?: ImageryPreview;
}

export interface PlantProvenance {
  source_name: string;
  source_record_id: string | null;
  source_url: string | null;
  outcome:
    | "county_resolved"
    | "county_native"
    | "synonyms_checked"
    | "not_listed"
    | "county_centroid_zone"
    | "unavailable";
}

export interface PlantAttributes {
  mature_height_m: number | null;
  shade_tolerance: string | null;
  drought_tolerance: string | null;
  growth_habits: string[] | null;
  growth_form: string | null;
  mature_width_m: number | null;
  pollinator_value: string | null;
}

export interface PlantRecommendation {
  common_name: string | null;
  scientific_name: string;
  native_status: "native";
  invasive_status: "not_listed_in_checked_sources";
  attributes: PlantAttributes;
  missing_attributes: (keyof PlantAttributes)[];
  provenance: PlantProvenance[];
}

export interface PlantRecommendationsResponse {
  strip_id: string;
  location: {
    county_fips: string;
    county_name: string;
    state_code: "TX";
    hardiness_zone: string | null;
    provenance: PlantProvenance[];
  };
  source_total: number;
  offset: number;
  next_offset: number | null;
  omissions: {
    native_status: number;
    invasive_status: number;
    identity: number;
  };
  recommendations: PlantRecommendation[];
}

interface ErrorResponse {
  error: {
    code: string;
    message: string;
    details: Record<string, string | number | boolean | null>;
  };
}

export class ApiError extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly status: number,
    readonly details: ErrorResponse["error"]["details"] = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

async function requestJson<Result>(path: string, init: RequestInit): Promise<Result> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiError("upstream_failure", "The API could not be reached.", 0);
  }

  let body: unknown;
  try {
    body = await response.json();
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiError("upstream_failure", "The API returned an unreadable response.", response.status);
  }
  if (!response.ok) {
    const error = isObject(body) && isObject(body.error) ? body.error : {};
    const details: ErrorResponse["error"]["details"] = {};
    if (isObject(error.details)) {
      for (const [key, value] of Object.entries(error.details)) {
        if (value === null || typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
          details[key] = value;
        }
      }
    }
    throw new ApiError(
      typeof error.code === "string" ? error.code : "upstream_failure",
      typeof error.message === "string" ? error.message : "The API could not complete the request.",
      response.status,
      details,
    );
  }
  if (!isObject(body)) throw new ApiError("upstream_failure", "The API returned an invalid response.", response.status);
  return body as Result;
}

function postSearch<Result>(
  path: string,
  request: ImagerySearchRequest,
  signal?: AbortSignal,
): Promise<Result> {
  return requestJson<Result>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
    signal,
  });
}

export async function searchImagery(
  request: ImagerySearchRequest,
  signal?: AbortSignal,
): Promise<ImagerySearchResponse> {
  const result = await postSearch<ImagerySearchResponse>("/api/imagery/search", request, signal);
  if (typeof result.item_id !== "string" || typeof result.acquired_at !== "string" ||
      !Number.isFinite(Date.parse(result.acquired_at)) || result.footprint?.type !== "Polygon" ||
      !Array.isArray(result.footprint.coordinates) || !Array.isArray(result.band_order)) {
    throw new ApiError("upstream_failure", "The API returned invalid imagery metadata.", 200);
  }
  return result;
}

export async function searchCandidates(
  request: ImagerySearchRequest,
  signal?: AbortSignal,
): Promise<CandidateCollection> {
  const result = await postSearch<CandidateCollection>("/api/areas/search?include_preview=true", request, signal);
  if (result.type !== "FeatureCollection" || !Array.isArray(result.features)) {
    throw new ApiError("upstream_failure", "The API returned invalid candidate data.", 200);
  }
  return result;
}

export async function getPlantRecommendations(
  stripId: string,
  longitude: number,
  latitude: number,
  offset: number,
  signal: AbortSignal,
): Promise<PlantRecommendationsResponse> {
  const params = new URLSearchParams({
    longitude: String(longitude),
    latitude: String(latitude),
    offset: String(offset),
  });
  const page = await requestJson<PlantRecommendationsResponse>(
    `/api/strips/${encodeURIComponent(stripId)}/plants?${params}`, {
      method: "GET",
      signal,
    },
  );
  if (
    page.strip_id !== stripId ||
    page.offset !== offset ||
    !page.location || !page.omissions || !Number.isInteger(page.source_total) ||
    !Array.isArray(page.recommendations) ||
    (page.next_offset !== null &&
      (!Number.isInteger(page.next_offset) || page.next_offset <= offset))
  ) {
    throw new ApiError("upstream_failure", "Unexpected plant catalogue page.", 200);
  }
  return page;
}
