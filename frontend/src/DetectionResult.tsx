import { useMemo, useRef, useState } from "react";

import type { BoundingBox, CandidateCollection, PolygonGeometry } from "./api";
import { FootprintMap, type PreviewStatus } from "./FootprintMap";
import { PlantRecommendations } from "./PlantRecommendations";

const formatNumber = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 6,
});

interface DetectionResultProps {
  bbox: BoundingBox;
  candidates: CandidateCollection;
  onRetrySearch: () => void;
}

export function DetectionResult({ bbox, candidates, onRetrySearch }: DetectionResultProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [showImagery, setShowImagery] = useState(true);
  const [showCandidatePolygons, setShowCandidatePolygons] = useState(true);
  const [previewStatus, setPreviewStatus] = useState<PreviewStatus>("loading");
  const candidateHeading = useRef<HTMLHeadingElement>(null);
  const preview = candidates.preview;
  const footprint = useMemo<PolygonGeometry>(() => {
    const [west, south, east, north] = bbox;
    return {
      type: "Polygon",
      coordinates: [
        [[west, south], [east, south], [east, north], [west, north], [west, south]],
      ],
    };
  }, [bbox]);
  const selected = candidates.features.find((candidate) => candidate.id === selectedId);
  const count = candidates.features.length;

  function clearSelection() {
    setSelectedId(null);
    candidateHeading.current?.focus();
  }

  return (
    <div className="result detection-workspace">
      <div className="detection-map-pane">
        <fieldset className="map-controls">
          <legend>Map layers</legend>
          <label>
            <input
              type="checkbox"
              checked={showImagery && Boolean(preview)}
              disabled={!preview || previewStatus === "error"}
              onChange={(event) => setShowImagery(event.target.checked)}
            />
            NAIP imagery
          </label>
          <label>
            <input
              type="checkbox"
              checked={showCandidatePolygons}
              onChange={(event) => setShowCandidatePolygons(event.target.checked)}
            />
            Candidate polygons
          </label>
        </fieldset>
        <FootprintMap
          footprint={footprint}
          candidates={candidates}
          preview={preview}
          showImagery={showImagery}
          showCandidatePolygons={showCandidatePolygons}
          onPreviewStatus={setPreviewStatus}
          selectedId={selectedId}
          onCandidateSelect={setSelectedId}
        />
        {preview && (
          <div className="preview-provenance">
            <p className="candidate-note">
              NAIP · Acquired {new Intl.DateTimeFormat(undefined, {
                dateStyle: "medium",
                timeZone: "UTC",
              }).format(new Date(preview.acquired_at))}
            </p>
            <p className="candidate-note">{preview.item_id} · {preview.width_px} × {preview.height_px} px</p>
          </div>
        )}
        {preview && previewStatus === "loading" && (
          <p className="candidate-note" role="status">Loading aerial preview…</p>
        )}
        {(!preview || previewStatus === "error") && (
          <div className="preview-error">
            <p className="candidate-note" role="alert">Aerial preview unavailable. You can still explore the candidate list.</p>
            <button type="button" className="secondary-button" onClick={onRetrySearch}>Retry area search</button>
          </div>
        )}
        <section className="metadata" aria-labelledby="candidate-heading">
          <div role="status">
            <h3 id="candidate-heading" tabIndex={-1} ref={candidateHeading}>
              {count === 0
                ? "No candidate strips found"
                : `${count} candidate ${count === 1 ? "strip" : "strips"}`}
            </h3>
          </div>
          {count === 0 ? (
            <p className="candidate-note">
              The detector found no strips that matched its filters in these bounds.
            </p>
          ) : (
            <>
              <p className="candidate-note">Select a polygon on the map or use the candidate buttons to view its details and native plants.</p>
              <ul className="candidate-list" aria-label="Candidate strips">
                {candidates.features.map((candidate) => (
                  <li key={candidate.id}>
                    <button
                      aria-pressed={candidate.id === selectedId}
                      aria-controls="plants-panel"
                      className="secondary-button candidate-button"
                      onClick={() => setSelectedId(candidate.id === selectedId ? null : candidate.id)}
                      type="button"
                    >
                      {candidate.id}
                    </button>
                  </li>
                ))}
              </ul>
              <div className="candidate-details" aria-live="polite">
                {selected && (
                  <>
                    <div className="selection-heading">
                      <h4>Selected strip {selected.id}</h4>
                      <button type="button" className="secondary-button clear-selection" onClick={clearSelection}>Clear selection</button>
                    </div>
                    <dl>
                      <div>
                        <dt>Area</dt>
                        <dd>{formatNumber.format(selected.properties.area_m2)} m²</dd>
                      </div>
                      <div>
                        <dt>Estimated width</dt>
                        <dd>{formatNumber.format(selected.properties.estimated_width_m)} m</dd>
                      </div>
                      <div>
                        <dt>Heuristic confidence</dt>
                        <dd>{formatNumber.format(selected.properties.confidence)} on a 0–1 scale</dd>
                      </div>
                    </dl>
                    <p className="candidate-note">
                      The raster-only detector scores vegetation and shape. Confidence is an
                      uncalibrated heuristic score. Verify sidewalks, curbs, and planting
                      suitability on site.
                    </p>
                    <a className="view-plants" href="#plants-heading">View native plants ↓</a>
                  </>
                )}
                {!selected && <p className="candidate-note">No candidate selected.</p>}
              </div>
            </>
          )}
        </section>
      </div>
      {selected ? <PlantRecommendations key={selected.id} candidate={selected} /> : (
        <section className="metadata plant-panel plant-placeholder" id="plants-panel" aria-labelledby="plants-heading">
          <div className="plant-panel__header">
            <h3 id="plants-heading" tabIndex={-1}>Native plants</h3>
            <p className="candidate-note">{count ? "Select a candidate to explore plants native to its county and compare their available characteristics." : "No candidates are available for plant recommendations. Try a different search area or acquisition year."}</p>
          </div>
          {count > 0 && <a className="view-plants" href="#candidate-heading">Choose a candidate ↑</a>}
        </section>
      )}
    </div>
  );
}
