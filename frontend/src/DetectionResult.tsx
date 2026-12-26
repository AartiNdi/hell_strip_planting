import { useMemo, useState } from "react";

import type { BoundingBox, CandidateCollection, PolygonGeometry } from "./api";
import { FootprintMap } from "./FootprintMap";

const formatNumber = new Intl.NumberFormat(undefined, {
  maximumFractionDigits: 6,
});

interface DetectionResultProps {
  bbox: BoundingBox;
  candidates: CandidateCollection;
}

export function DetectionResult({ bbox, candidates }: DetectionResultProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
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

  return (
    <div className="result">
      <FootprintMap
        footprint={footprint}
        candidates={candidates}
        selectedId={selectedId}
        onCandidateSelect={setSelectedId}
      />
      <section className="metadata" aria-labelledby="candidate-heading">
        <div role="status">
          <h3 id="candidate-heading">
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
            <p className="candidate-note">Select a polygon on the map or choose a strip below.</p>
            <ul className="candidate-list" aria-label="Candidate strips">
              {candidates.features.map((candidate) => (
                <li key={candidate.id}>
                  <button
                    aria-pressed={candidate.id === selectedId}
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
                  <h4>Selected strip {selected.id}</h4>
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
                </>
              )}
            </div>
          </>
        )}
      </section>
    </div>
  );
}
