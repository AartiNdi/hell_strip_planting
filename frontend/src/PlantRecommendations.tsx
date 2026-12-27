import { useEffect, useMemo, useState } from "react";

import {
  ApiError,
  getPlantRecommendations,
  type PlantAttributes,
  type PlantProvenance,
  type PlantRecommendation,
  type PlantRecommendationsResponse,
  type StripCandidate,
} from "./api";
import { candidateLocation } from "./candidateLocation";

const ATTRIBUTE_LABELS: Record<keyof PlantAttributes, string> = {
  mature_height_m: "Mature height",
  mature_width_m: "Mature width",
  growth_habits: "Growth habit",
  growth_form: "Growth form",
  shade_tolerance: "Shade tolerance",
  drought_tolerance: "Drought tolerance",
  pollinator_value: "Pollinator value",
};

const OUTCOME_LABELS: Record<PlantProvenance["outcome"], string> = {
  county_resolved: "County identified",
  county_native: "County native status confirmed",
  synonyms_checked: "Scientific-name synonyms checked",
  not_listed: "Not listed in this source",
  county_centroid_zone: "Approximate county-centroid hardiness zone",
  unavailable: "Information unavailable",
};

const PROVIDER_LABELS: Record<string, string> = {
  county_lookup: "The US Census county lookup",
  rootfast_county: "The Rootfast county catalogue",
  rootfast_detail: "The Rootfast plant detail service",
  rootfast_synonyms: "The Rootfast scientific-name check",
  tda_list: "The Texas Department of Agriculture list check",
  tisi_list: "The Texas Invasive Species Institute list check",
};

const numberFormat = new Intl.NumberFormat(undefined, { maximumFractionDigits: 3 });

interface RequestState {
  pages: PlantRecommendationsResponse[];
  offset: number;
  attempt: number;
  status: "loading" | "ready" | "error";
  error?: string;
}

function attributeValue(value: PlantAttributes[keyof PlantAttributes]) {
  if (value === null) return "Not available";
  if (typeof value === "number") return `${numberFormat.format(value)} m`;
  return Array.isArray(value) ? value.join(", ") : value;
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === "no_coverage" || error.code === "invalid_request") return error.message;
    const stage = error.details.stage;
    const provider = typeof stage === "string" ? PROVIDER_LABELS[stage] : undefined;
    if (error.details.reason === "pdf_changed_or_invalid" && stage === "tda_list") {
      return "The Texas regulatory list could not be verified. The source needs review before plants can be recommended.";
    }
    if (provider) return `${provider} could not be completed. Try again.`;
  }
  return "Plant recommendations could not be loaded. Check the API and try again.";
}

function Sources({ entries, label }: { entries: PlantProvenance[]; label: string }) {
  return (
    <details className="plant-sources">
      <summary>{label}</summary>
      <ul>
        {entries.map((source, index) => (
          <li key={`${source.source_name}-${source.outcome}-${index}`}>
            {source.source_url && /^https?:\/\//i.test(source.source_url) ? (
              <a href={source.source_url} target="_blank" rel="noreferrer">{source.source_name}</a>
            ) : (
              <strong>{source.source_name}</strong>
            )}
            <span>{OUTCOME_LABELS[source.outcome]}</span>
            {source.source_record_id && <small>Record: {source.source_record_id}</small>}
          </li>
        ))}
      </ul>
    </details>
  );
}

function PlantCard({ plant }: { plant: PlantRecommendation }) {
  return (
    <li className="plant-card">
      <div className="plant-card__heading">
        <h4>{plant.common_name || plant.scientific_name}</h4>
        {plant.common_name && <p className="plant-scientific-name">{plant.scientific_name}</p>}
      </div>
      <dl className="plant-attributes">
        {(Object.keys(ATTRIBUTE_LABELS) as (keyof PlantAttributes)[]).map((attribute) => {
          const value = plant.attributes[attribute];
          const missing = plant.missing_attributes.includes(attribute) || value === null;
          return (
            <div key={attribute}>
              <dt>{ATTRIBUTE_LABELS[attribute]}</dt>
              <dd className={missing ? "plant-attribute--missing" : undefined}>
                {missing ? "Not available" : attributeValue(value)}
              </dd>
            </div>
          );
        })}
      </dl>
      <Sources entries={plant.provenance} label="Plant sources" />
    </li>
  );
}

export function PlantRecommendations({ candidate }: { candidate: StripCandidate }) {
  const position = useMemo(() => candidateLocation(candidate.geometry), [candidate.geometry]);
  const [longitude, latitude] = position ?? [];
  const [state, setState] = useState<RequestState>({
    pages: [], offset: 0, attempt: 0, status: "loading",
  });
  const { offset, attempt } = state;

  useEffect(() => {
    if (longitude === undefined || latitude === undefined) return;
    const controller = new AbortController();
    void getPlantRecommendations(candidate.id, longitude, latitude, offset, controller.signal)
      .then((page) => {
        if (controller.signal.aborted) return;
        setState((current) => ({
          ...current, status: "ready", pages: [...current.pages, page], error: undefined,
        }));
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setState((current) => ({ ...current, status: "error", error: errorMessage(error) }));
      });
    return () => controller.abort();
  }, [candidate.id, longitude, latitude, offset, attempt]);

  const page = state.pages.at(-1);
  const plants = state.pages.flatMap((result) => result.recommendations);
  const omissions = state.pages.reduce(
    (totals, result) => ({
      native_status: totals.native_status + result.omissions.native_status,
      invasive_status: totals.invasive_status + result.omissions.invasive_status,
      identity: totals.identity + result.omissions.identity,
    }),
    { native_status: 0, invasive_status: 0, identity: 0 },
  );
  const omittedCount = omissions.native_status + omissions.invasive_status + omissions.identity;
  const hasMore = page !== undefined && page.next_offset !== null;

  function loadNextPage() {
    const nextOffset = page?.next_offset;
    if (nextOffset == null) return;
    setState((current) => ({ ...current, offset: nextOffset, status: "loading" }));
  }

  function retry() {
    setState((current) => ({ ...current, attempt: current.attempt + 1, status: "loading", error: undefined }));
  }

  return (
    <section className="metadata plant-panel" aria-labelledby="plants-heading">
      <div className="plant-panel__header">
        <h3 id="plants-heading">Native plant recommendations</h3>
        <p className="candidate-note">Suitability for this particular planting strip has not been assessed.</p>
      </div>
      {!position ? (
        <p className="plant-feedback" role="alert">A location could not be identified for this candidate.</p>
      ) : (
        <>
          {page && (
            <>
              <div className="plant-location">
                <div>
                  <span>County</span>
                  <strong>{page.location.county_name}, {page.location.state_code}</strong>
                </div>
                <div>
                  <span>Approx. hardiness zone</span>
                  <strong>{page.location.hardiness_zone ?? "Not available"}</strong>
                </div>
              </div>
              <Sources entries={page.location.provenance} label="Location sources" />
              <p className="candidate-note plant-eligibility">
                Returned plants are native to this county and were absent from both checked Texas invasive plant lists.
              </p>
              <div className="plant-page-summary" role="status">
                <strong>{plants.length} eligible {plants.length === 1 ? "plant" : "plants"} shown</strong>
                <span>{numberFormat.format(page.next_offset ?? page.source_total)} of {numberFormat.format(page.source_total)} native taxon records examined</span>
                {omittedCount > 0 && (
                  <span>Excluded {omittedCount} ({omissions.native_status} native status, {omissions.invasive_status} invasive status, {omissions.identity} unresolved identity).</span>
                )}
              </div>
              {plants.length > 0 && (
                <ul className="plant-list" aria-label="Eligible native plants">
                  {plants.map((plant, index) => <PlantCard key={`${plant.scientific_name}-${index}`} plant={plant} />)}
                </ul>
              )}
              {state.status === "ready" && page.recommendations.length === 0 && (
                <p className="plant-feedback" role="status">
                  {hasMore
                    ? "No eligible plants on this page. More native taxa remain to check."
                    : plants.length === 0
                      ? "No eligible native plants found in the checked county catalogue."
                      : "No additional eligible plants on the final page."}
                </p>
              )}
            </>
          )}
          {state.status === "loading" && (
            <p className="plant-feedback plant-loading" role="status">
              <span className="spinner" aria-hidden="true" />
              {page ? "Checking more native plants…" : "Loading native plants…"}
            </p>
          )}
          {state.status === "error" && (
            <div className="plant-error" role="alert">
              <strong>Plant recommendations unavailable</strong>
              <p>{state.error}</p>
              <button className="secondary-button" onClick={retry} type="button">Retry plant recommendations</button>
            </div>
          )}
          {state.status === "ready" && hasMore && (
            <button className="secondary-button plant-next" onClick={loadNextPage} type="button">Load more plants</button>
          )}
        </>
      )}
    </section>
  );
}
