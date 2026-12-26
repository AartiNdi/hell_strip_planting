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

interface ErrorResponse {
  error: {
    code: string;
    message: string;
    details: Record<string, string | number | boolean | null>;
  };
}

export class ImageryApiError extends Error {
  constructor(
    readonly code: string,
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ImageryApiError";
  }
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
  const body = (await response.json()) as Result | ErrorResponse;

  if (!response.ok) {
    const error = (body as ErrorResponse).error;
    throw new ImageryApiError(error.code, error.message, response.status);
  }

  return body as Result;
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
