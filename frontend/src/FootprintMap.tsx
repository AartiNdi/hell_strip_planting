import { useEffect, useRef } from "react";
import {
  Map as MapLibreMap,
  setWorkerUrl,
  type Map as MapLibreMapType,
} from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";

import type { CandidateCollection, PolygonGeometry } from "./api";

interface FootprintMapProps {
  footprint: PolygonGeometry;
  candidates?: CandidateCollection;
  selectedId?: string | null;
  onCandidateSelect?: (id: string | null) => void;
}

const FOOTPRINT_SOURCE = "imagery-footprint";
const CANDIDATE_SOURCE = "strip-candidates";
const CANDIDATE_FILL = "strip-candidates-fill";
const SELECTION_LINE = "strip-candidate-selected";

function highlightSelection(map: MapLibreMapType, selectedId: string | null | undefined) {
  map.setFilter(SELECTION_LINE, ["==", ["get", "candidate_id"], selectedId ?? ""]);
}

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
  map.addSource(FOOTPRINT_SOURCE, {
    type: "geojson",
    data: footprintFeature(footprint),
  });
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

  map.fitBounds(footprintBounds(footprint), {
    padding: 48,
    duration: 0,
    maxZoom: 18,
  });
}

function showCandidates(
  map: MapLibreMapType,
  candidates: CandidateCollection,
  onSelect?: (id: string | null) => void,
) {
  // Keep the API's string identifiers available in MapLibre's rendered tiles.
  map.addSource(CANDIDATE_SOURCE, {
    type: "geojson",
    data: {
      ...candidates,
      features: candidates.features.map((candidate) => ({
        ...candidate,
        properties: { ...candidate.properties, candidate_id: candidate.id },
      })),
    },
  });
  map.addLayer({
    id: CANDIDATE_FILL,
    type: "fill",
    source: CANDIDATE_SOURCE,
    paint: {
      "fill-color": "#277453",
      "fill-opacity": 0.72,
      "fill-outline-color": "#183f30",
    },
  });
  map.addLayer({
    id: SELECTION_LINE,
    type: "line",
    source: CANDIDATE_SOURCE,
    filter: ["==", ["get", "candidate_id"], ""],
    paint: { "line-color": "#45268a", "line-width": 4 },
  });

  map.on("click", (event) => {
    const [feature] = map.queryRenderedFeatures(event.point, { layers: [CANDIDATE_FILL] });
    const id = feature?.properties.candidate_id;
    onSelect?.(typeof id === "string" ? id : null);
  });
}

export function FootprintMap({
  footprint,
  candidates,
  selectedId,
  onCandidateSelect,
}: FootprintMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMapType | null>(null);
  const selectedIdRef = useRef(selectedId);

  useEffect(() => {
    selectedIdRef.current = selectedId;
    const map = mapRef.current;
    if (map?.getLayer(SELECTION_LINE)) highlightSelection(map, selectedId);
  }, [selectedId]);

  useEffect(() => {
    if (!containerRef.current) return;

    // Vite relocates the main MapLibre module; give it the bundled worker URL.
    setWorkerUrl(workerUrl);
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
    map.once("style.load", () => {
      showFootprint(map, footprint);
      if (candidates) {
        showCandidates(map, candidates, onCandidateSelect);
        highlightSelection(map, selectedIdRef.current);
      }
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [footprint, candidates, onCandidateSelect]);

  return (
    <div className="map-frame">
      <div
        aria-label={candidates ? "Candidate strips map" : "Returned imagery footprint"}
        className="map-canvas"
        ref={containerRef}
      />
      <p className="map-caption">
        {candidates
          ? "Orange: search bounds · Green: candidates · Purple: selected"
          : "Requested footprint · no external basemap configured"}
      </p>
    </div>
  );
}
