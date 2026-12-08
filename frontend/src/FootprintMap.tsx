import { useEffect, useRef } from "react";
import {
  type GeoJSONSource,
  Map as MapLibreMap,
  type Map as MapLibreMapType,
} from "maplibre-gl";

import type { PolygonGeometry } from "./api";

interface FootprintMapProps {
  footprint: PolygonGeometry;
}

const FOOTPRINT_SOURCE = "imagery-footprint";

function footprintFeature(footprint: PolygonGeometry) {
  return {
    type: "Feature" as const,
    properties: {},
    geometry: footprint,
  };
}

function footprintBounds(
  footprint: PolygonGeometry,
): [[number, number], [number, number]] {
  const ring = footprint.coordinates[0];
  const longitudes = ring.map(([longitude]) => longitude);
  const latitudes = ring.map(([, latitude]) => latitude);

  return [
    [Math.min(...longitudes), Math.min(...latitudes)],
    [Math.max(...longitudes), Math.max(...latitudes)],
  ];
}

function showFootprint(map: MapLibreMapType, footprint: PolygonGeometry) {
  const source = map.getSource(FOOTPRINT_SOURCE) as GeoJSONSource | undefined;
  const feature = footprintFeature(footprint);

  if (source) {
    source.setData(feature);
  } else {
    map.addSource(FOOTPRINT_SOURCE, { type: "geojson", data: feature });
    map.addLayer({
      id: "imagery-footprint-fill",
      type: "fill",
      source: FOOTPRINT_SOURCE,
      paint: {
        "fill-color": "#f4a261",
        "fill-opacity": 0.28,
      },
    });
    map.addLayer({
      id: "imagery-footprint-line",
      type: "line",
      source: FOOTPRINT_SOURCE,
      paint: {
        "line-color": "#d45f32",
        "line-width": 3,
      },
    });
  }

  map.fitBounds(footprintBounds(footprint), {
    padding: 48,
    duration: 0,
    maxZoom: 18,
  });
}

export function FootprintMap({ footprint }: FootprintMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMapType | null>(null);
  const footprintRef = useRef(footprint);

  useEffect(() => {
    if (!containerRef.current) return;

    const map = new MapLibreMap({
      container: containerRef.current,
      center: [0, 0],
      zoom: 1,
      attributionControl: false,
      style: {
        version: 8,
        sources: {},
        layers: [
          {
            id: "background",
            type: "background",
            paint: { "background-color": "#e9eee8" },
          },
        ],
      },
    });
    mapRef.current = map;
    map.once("load", () => showFootprint(map, footprintRef.current));

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    footprintRef.current = footprint;
    const map = mapRef.current;
    if (map?.loaded()) showFootprint(map, footprint);
  }, [footprint]);

  return (
    <div className="map-frame">
      <div
        aria-label="Returned imagery footprint"
        className="map-canvas"
        ref={containerRef}
      />
      <p className="map-caption">
        Requested footprint · no external basemap configured
      </p>
    </div>
  );
}
