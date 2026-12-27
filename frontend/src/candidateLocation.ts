import type { PolygonGeometry } from "./api";

/** Find an interior EPSG:4326 point for a candidate, including concave rings and holes. */
export function candidateLocation(geometry: PolygonGeometry): [number, number] | null {
  const rings = geometry.coordinates;
  const latitudes = [...new Set(rings.flatMap((ring) => ring.map(([, y]) => y)))].sort(
    (a, b) => a - b,
  );
  if (latitudes.length < 2) return null;

  // Choose a scanline near the vertical midpoint, between rather than on vertices.
  const center = (latitudes[0] + latitudes[latitudes.length - 1]) / 2;
  const upper = latitudes.findIndex((y) => y > center);
  if (upper < 1) return null;
  const latitude = (latitudes[upper - 1] + latitudes[upper]) / 2;
  const intersections: number[] = [];
  for (const ring of rings) {
    for (let i = 1; i < ring.length; i += 1) {
      const [x1, y1] = ring[i - 1];
      const [x2, y2] = ring[i];
      if ((y1 > latitude) !== (y2 > latitude)) {
        intersections.push(x1 + ((latitude - y1) * (x2 - x1)) / (y2 - y1));
      }
    }
  }
  intersections.sort((a, b) => a - b);

  // Even–odd pairs describe interior intervals, with hole interiors excluded.
  if (intersections.length % 2 !== 0) return null;
  let widest = 0;
  let longitude: number | null = null;
  for (let i = 0; i < intersections.length; i += 2) {
    const width = intersections[i + 1] - intersections[i];
    if (width > widest) {
      widest = width;
      longitude = intersections[i] + width / 2;
    }
  }
  return longitude === null ? null : [longitude, latitude];
}
