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

export async function searchImagery(
  request: ImagerySearchRequest,
): Promise<ImagerySearchResponse> {
  const response = await fetch("/api/imagery/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  const body = (await response.json()) as ImagerySearchResponse | ErrorResponse;

  if (!response.ok) {
    const error = (body as ErrorResponse).error;
    throw new ImageryApiError(error.code, error.message, response.status);
  }

  return body as ImagerySearchResponse;
}
