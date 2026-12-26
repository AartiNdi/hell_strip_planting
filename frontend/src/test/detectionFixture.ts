import type { CandidateCollection } from "../api";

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
