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

async function readResponse<Result>(response: Response): Promise<Result> {
  const body = (await response.json()) as Result | ErrorResponse;
  if (!response.ok) {
    const error = (body as Partial<ErrorResponse> | null)?.error;
    throw new ApiError(
      error?.code ?? "upstream_failure",
      error?.message ?? "The API could not complete the request.",
      response.status,
      error?.details,
    );
  }
  return body as Result;
}

async function postSearch<Result>(
  path: string,
  request: ImagerySearchRequest,
): Promise<Result> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  return readResponse<Result>(response);
}

export function searchImagery(
  request: ImagerySearchRequest,
): Promise<ImagerySearchResponse> {
  return postSearch("/api/imagery/search", request);
}

export function searchCandidates(
  request: ImagerySearchRequest,
): Promise<CandidateCollection> {
  return postSearch("/api/areas/search?include_preview=true", request);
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
  const page = await readResponse<PlantRecommendationsResponse>(
    await fetch(`/api/strips/${encodeURIComponent(stripId)}/plants?${params}`, {
      method: "GET",
      signal,
    }),
  );
  if (
    page.strip_id !== stripId ||
    page.offset !== offset ||
    !Array.isArray(page.recommendations) ||
    (page.next_offset !== null &&
      (!Number.isInteger(page.next_offset) || page.next_offset <= offset))
  ) {
    throw new Error("Unexpected plant catalogue page.");
  }
  return page;
}
