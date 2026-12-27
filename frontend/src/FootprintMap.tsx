import { useEffect, useId, useRef, useState } from "react";
import {
  Map as MapLibreMap,
  setWorkerUrl,
  type Map as MapLibreMapType,
} from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";

import type { CandidateCollection, ImageryPreview, PolygonGeometry } from "./api";

export type PreviewStatus = "loading" | "ready" | "error";

interface FootprintMapProps {
  footprint: PolygonGeometry;
  candidates?: CandidateCollection;
  preview?: ImageryPreview;
  showImagery?: boolean;
  showCandidatePolygons?: boolean;
  onPreviewStatus?: (status: PreviewStatus) => void;
  selectedId?: string | null;
  onCandidateSelect?: (id: string | null) => void;
}

const FOOTPRINT_SOURCE = "imagery-footprint";
const PREVIEW_LAYER = "naip-preview";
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

function showFootprint(map: MapLibreMapType, footprint: PolygonGeometry, hasPreview: boolean) {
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
      "fill-opacity": hasPreview ? 0 : 0.28,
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

  fitArea(map, footprint);
}

function fitArea(map: MapLibreMapType, footprint: PolygonGeometry) {
  map.fitBounds(footprintBounds(footprint), {
    padding: 48,
    duration: 0,
    maxZoom: 18,
  });
}

function addImageryPreview(
  map: MapLibreMapType,
  preview: ImageryPreview,
  onStatus?: (status: PreviewStatus) => void,
) {
  onStatus?.("loading");
  map.on("sourcedata", (event) => {
    if (event.sourceId === PREVIEW_LAYER && event.sourceDataType === "metadata") {
      onStatus?.("ready");
    }
  });
  map.on("error", (event) => {
    if ("sourceId" in event && event.sourceId === PREVIEW_LAYER) onStatus?.("error");
  });
  map.addSource(PREVIEW_LAYER, {
    type: "image",
    url: `data:image/png;base64,${preview.png_base64}`,
    coordinates: preview.coordinates,
  });
  map.addLayer({
    id: PREVIEW_LAYER,
    type: "raster",
    source: PREVIEW_LAYER,
    paint: { "raster-fade-duration": 0 },
  });
}

function setLayerVisibility(map: MapLibreMapType, id: string, visible: boolean) {
  if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", visible ? "visible" : "none");
}

function applyVisibility(map: MapLibreMapType, imagery: boolean, candidates: boolean) {
  setLayerVisibility(map, PREVIEW_LAYER, imagery);
  setLayerVisibility(map, CANDIDATE_FILL, candidates);
  setLayerVisibility(map, SELECTION_LINE, candidates);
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
      type: candidates.type,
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
      "fill-opacity": 0.4,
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
  preview,
  showImagery = true,
  showCandidatePolygons = true,
  onPreviewStatus,
  selectedId,
  onCandidateSelect,
}: FootprintMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMapType | null>(null);
  const [status, setStatus] = useState<PreviewStatus>("loading");
  const [attempt, setAttempt] = useState(0);
  const helpId = useId();
  const selectedIdRef = useRef(selectedId);
  const visibilityRef = useRef({ imagery: showImagery, candidates: showCandidatePolygons });

  useEffect(() => {
    visibilityRef.current = { imagery: showImagery, candidates: showCandidatePolygons };
    const map = mapRef.current;
    if (map) applyVisibility(map, showImagery, showCandidatePolygons);
  }, [showImagery, showCandidatePolygons]);

  useEffect(() => {
    selectedIdRef.current = selectedId;
    const map = mapRef.current;
    if (map?.getLayer(SELECTION_LINE)) highlightSelection(map, selectedId);
  }, [selectedId]);

  useEffect(() => {
    if (!containerRef.current) return;

    // Vite relocates the main MapLibre module; give it the bundled worker URL.
    let disposed = false;
    let map: MapLibreMapType | undefined;
    let loaded = false;
    function failMap() {
      queueMicrotask(() => {
        if (!disposed) {
          setStatus("error");
          if (preview) onPreviewStatus?.("error");
        }
      });
    }
    try {
      setWorkerUrl(workerUrl);
      map = new MapLibreMap({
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
      const activeMap = map;
      mapRef.current = activeMap;
      activeMap.getCanvas().setAttribute("aria-label", candidates ? "Candidate strips map" : "Returned imagery footprint");
      activeMap.getCanvas().setAttribute("aria-describedby", helpId);
      activeMap.on("error", (event) => {
        if (!loaded && !("sourceId" in event && event.sourceId === PREVIEW_LAYER)) failMap();
      });
      activeMap.once("style.load", () => {
        if (disposed) return;
        try {
          if (preview) addImageryPreview(activeMap, preview, onPreviewStatus);
          showFootprint(activeMap, footprint, Boolean(preview));
          if (candidates) {
            showCandidates(activeMap, candidates, onCandidateSelect);
            highlightSelection(activeMap, selectedIdRef.current);
          }
          applyVisibility(activeMap, visibilityRef.current.imagery, visibilityRef.current.candidates);
          loaded = true;
          setStatus("ready");
        } catch {
          failMap();
        }
      });
    } catch {
      failMap();
    }

    return () => {
      disposed = true;
      map?.remove();
      mapRef.current = null;
    };
  }, [footprint, candidates, preview, onCandidateSelect, onPreviewStatus, attempt, helpId]);

  return (
    <div className="map-widget">
      <div className="map-toolbar" aria-label="Map navigation" role="group">
        <button type="button" className="secondary-button" disabled={status !== "ready"} onClick={() => mapRef.current?.zoomIn({ duration: 0 })}>Zoom in</button>
        <button type="button" className="secondary-button" disabled={status !== "ready"} onClick={() => mapRef.current?.zoomOut({ duration: 0 })}>Zoom out</button>
        <button type="button" className="secondary-button" disabled={status !== "ready"} onClick={() => { if (mapRef.current) fitArea(mapRef.current, footprint); }}>Fit area</button>
      </div>
      <div className="map-frame">
        <div className="map-canvas" ref={containerRef} hidden={status === "error"} />
        {status === "loading" && <p className="map-feedback" role="status">Loading map…</p>}
        {status === "error" && (
          <div className="map-feedback map-failure">
            <p role="alert">Map unavailable. Search details remain available below. Check that your browser supports WebGL.</p>
            <button type="button" className="secondary-button" onClick={() => { setStatus("loading"); setAttempt((current) => current + 1); }}>Retry map</button>
          </div>
        )}
      </div>
      <p className="map-caption" id={helpId}>
        {candidates
          ? "Orange: search bounds · Green: candidates · Purple: selected"
          : "Requested footprint · no external basemap configured"}
        {" · Use arrow keys to pan, + or − to zoom when the map is focused."}
      </p>
    </div>
  );
}
