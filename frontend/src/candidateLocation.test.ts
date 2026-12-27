import { describe, expect, it } from "vitest";
import { candidateLocation } from "./candidateLocation";
import { candidateFixture } from "./test/detectionFixture";

describe("candidate interior location", () => {
  it("uses the center of a rectangular candidate in longitude/latitude order", () => {
    const point = candidateLocation(candidateFixture.features[0].geometry);
    expect(point?.[0]).toBeCloseTo(-95.41125, 8);
    expect(point?.[1]).toBeCloseTo(30.21662, 8);
  });

  it("selects an interior interval for a concave polygon whose bounds center is outside", () => {
    expect(candidateLocation({ type: "Polygon", coordinates: [[
      [0, 0], [4, 0], [4, 1], [1, 1], [1, 3], [4, 3], [4, 4], [0, 4], [0, 0],
    ]] })).toEqual([0.5, 2]);
  });

  it("keeps the representative point outside a polygon hole", () => {
    expect(candidateLocation({ type: "Polygon", coordinates: [
      [[0, 0], [6, 0], [6, 6], [0, 6], [0, 0]],
      [[2, 2], [4, 2], [4, 4], [2, 4], [2, 2]],
    ] })).toEqual([1, 3]);
  });

  it("returns no location for a degenerate ring", () => {
    expect(candidateLocation({ type: "Polygon", coordinates: [[[0, 0], [1, 0], [0, 0]]] })).toBeNull();
  });
});
