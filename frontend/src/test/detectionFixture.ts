import type { CandidateCollection, ImageryPreview } from "../api";

export const previewFixture: ImageryPreview = {
  item_id: "naip-preview-test",
  acquired_at: "2024-08-20T15:30:00Z",
  png_base64: "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAACklEQVR4nGMAAQAABQABDQottAAAAABJRU5ErkJggg==",
  width_px: 1,
  height_px: 1,
  coordinates: [
    [-95.4115, 30.2175], [-95.4105, 30.2175],
    [-95.4105, 30.2165], [-95.4115, 30.2165],
  ],
};

export const candidateFixture: CandidateCollection = {
  type: "FeatureCollection",
  features: [
    {
      type: "Feature",
      id: "strip-001",
      geometry: {
        type: "Polygon",
        coordinates: [[
          [-95.4114, 30.2166], [-95.4111, 30.2166], [-95.4111, 30.21664],
          [-95.4114, 30.21664], [-95.4114, 30.2166],
        ]],
      },
      properties: { area_m2: 48.2, estimated_width_m: 2.4, confidence: 0.72 },
    },
    {
      type: "Feature",
      id: "strip-002",
      geometry: {
        type: "Polygon",
        coordinates: [[
          [-95.4109, 30.2168], [-95.4106, 30.2168], [-95.4106, 30.21686],
          [-95.4109, 30.21686], [-95.4109, 30.2168],
        ]],
      },
      properties: { area_m2: 64, estimated_width_m: 3.1, confidence: 0.58 },
    },
  ],
};
