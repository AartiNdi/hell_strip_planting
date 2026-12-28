import { useEffect, useRef, useState, type FormEvent } from "react";

import {
  searchCandidates,
  searchImagery,
  type BoundingBox,
  type CandidateCollection,
  type ImagerySearchRequest,
  type ImagerySearchResponse,
} from "./api";
import { DetectionResult } from "./DetectionResult";
import { describeApiError, type UiError } from "./errors";
import { FootprintMap } from "./FootprintMap";

type SearchMode = "imagery" | "detection";

type SubmittedSearch = { mode: SearchMode; request: ImagerySearchRequest };
type SearchState =
  | { status: "idle" }
  | ({ status: "loading" } & SubmittedSearch)
  | ({ status: "cancelled" } & SubmittedSearch)
  | { status: "success"; mode: "imagery"; result: ImagerySearchResponse; request: ImagerySearchRequest }
  | { status: "success"; mode: "detection"; result: CandidateCollection; request: ImagerySearchRequest }
  | ({ status: "error"; error: UiError } & SubmittedSearch);

interface FormValues {
  west: string;
  south: string;
  east: string;
  north: string;
  year: string;
}

interface FormError {
  message: string;
  fields: (keyof FormValues)[];
}

const INITIAL_VALUES: FormValues = {
  west: "-95.4115",
  south: "30.2165",
  east: "-95.4105",
  north: "30.2175",
  year: "",
};

const COORDINATES: Array<keyof Omit<FormValues, "year">> = ["west", "south", "east", "north"];

function parseRequest(values: FormValues): ImagerySearchRequest | FormError {
  const invalidNumbers = COORDINATES.filter((name) => values[name].trim() === "" || !Number.isFinite(Number(values[name])));
  if (invalidNumbers.length) {
    return { message: "Enter a number for every bounding-box coordinate.", fields: invalidNumbers };
  }

  const invalidBounds = COORDINATES.filter((name) => {
    const limit = name === "west" || name === "east" ? 180 : 90;
    return Math.abs(Number(values[name])) > limit;
  });
  if (invalidBounds.length) {
    return {
      message: "Longitudes must be between −180 and 180, and latitudes between −90 and 90.",
      fields: invalidBounds,
    };
  }

  const [west, south, east, north] = COORDINATES.map((name) => Number(values[name])) as BoundingBox;
  if (west >= east || south >= north) {
    return {
      message: "West must be less than east, and south must be less than north.",
      fields: [...(west >= east ? ["west", "east"] as const : []), ...(south >= north ? ["south", "north"] as const : [])],
    };
  }

  const request: ImagerySearchRequest = { bbox: [west, south, east, north] };
  if (values.year.trim() !== "") {
    const year = Number(values.year);
    if (!Number.isInteger(year) || year < 1900 || year > 9999) {
      return { message: "Year must be a whole number between 1900 and 9999.", fields: ["year"] };
    }
    request.year = year;
  }
  return request;
}

function matchesRequest(values: FormValues, request: ImagerySearchRequest) {
  const parsed = parseRequest(values);
  return "bbox" in parsed && parsed.year === request.year && parsed.bbox.every((value, i) => value === request.bbox[i]);
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short", timeZone: "UTC" }).format(new Date(value));
}

function SearchContext({ state, changed }: { state: Exclude<SearchState, { status: "idle" }>; changed: boolean }) {
  const [west, south, east, north] = state.request.bbox;
  return (
    <div className="search-context">
      <div>
        <strong>{state.mode === "detection" ? "Candidate search" : "Imagery search"} · {state.request.year ?? "Latest available"}</strong>
        <span>Submitted bounds: {west}, {south} to {east}, {north}</span>
      </div>
      {changed && <p role="status">Search inputs changed. Run a new search to use the updated area or year.</p>}
    </div>
  );
}

function SearchFeedback({ state, onCancel, onRetry, onEdit }: {
  state: Exclude<SearchState, { status: "success" }>;
  onCancel: () => void;
  onRetry: () => void;
  onEdit: () => void;
}) {
  if (state.status === "idle") {
    return (
      <div className="empty-state">
        <h3>Choose a small search area</h3>
        <p>Find candidate strips, then select a polygon to explore locally native plants. You can also inspect NAIP imagery coverage separately.</p>
      </div>
    );
  }
  if (state.status === "loading") {
    return (
      <div className="empty-state">
        <span aria-hidden="true" className="spinner" />
        <div role="status">
          <h3>{state.mode === "detection" ? "Finding candidate strips…" : "Searching imagery…"}</h3>
          <p>The service is finding coverage and reading the bounded raster window.</p>
        </div>
        <button type="button" className="secondary-button feedback-action" onClick={onCancel}>Cancel search</button>
      </div>
    );
  }
  if (state.status === "cancelled") {
    return (
      <div className="empty-state">
        <div role="status"><h3>Search cancelled</h3><p>Submit a new area or retry the last search.</p></div>
        <button type="button" className="secondary-button feedback-action" onClick={onRetry}>Retry last search</button>
      </div>
    );
  }
  return (
    <div className={`empty-state empty-state--${state.error.kind}`}>
      <div role="alert">
        <h3>{state.error.title}</h3>
        <p>{state.error.message}</p>
      </div>
      <button type="button" className="secondary-button feedback-action" onClick={state.error.retryable ? onRetry : onEdit}>
        {state.error.retryable ? "Retry last search" : "Edit search area"}
      </button>
    </div>
  );
}

export function App() {
  const [values, setValues] = useState(INITIAL_VALUES);
  const [state, setState] = useState<SearchState>({ status: "idle" });
  const [formError, setFormError] = useState<FormError | null>(null);
  const requestRef = useRef<AbortController | null>(null);
  const formRef = useRef<HTMLFormElement>(null);
  const resultsHeading = useRef<HTMLHeadingElement>(null);

  useEffect(() => () => requestRef.current?.abort(), []);

  function focusField(name: keyof FormValues = "west") {
    formRef.current?.querySelector<HTMLInputElement>(`input[name="${name}"]`)?.focus();
  }

  function updateValue(name: keyof FormValues, value: string) {
    setValues((current) => ({ ...current, [name]: value }));
    setFormError(null);
  }

  async function runSearch(mode: SearchMode, request: ImagerySearchRequest) {
    if (requestRef.current) return;
    const controller = new AbortController();
    requestRef.current = controller;
    setFormError(null);
    setState({ status: "loading", mode, request });
    resultsHeading.current?.focus();
    try {
      if (mode === "detection") {
        const result = await searchCandidates(request, controller.signal);
        if (!controller.signal.aborted) setState({ status: "success", mode, result, request });
      } else {
        const result = await searchImagery(request, controller.signal);
        if (!controller.signal.aborted) setState({ status: "success", mode, result, request });
      }
    } catch (error) {
      if (!controller.signal.aborted) setState({ status: "error", mode, request, error: describeApiError(error, mode) });
    } finally {
      if (requestRef.current === controller) requestRef.current = null;
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (requestRef.current) return;
    const submitter = (event.nativeEvent as SubmitEvent).submitter;
    const mode = submitter?.getAttribute("value") === "imagery" ? "imagery" : "detection";
    const parsed = parseRequest(values);
    if ("message" in parsed) {
      setFormError(parsed);
      focusField(parsed.fields[0]);
      return;
    }
    void runSearch(mode, parsed);
  }

  function retryLastSearch() {
    if (state.status !== "idle") void runSearch(state.mode, state.request);
  }

  function cancelSearch() {
    if (state.status !== "loading") return;
    requestRef.current?.abort();
    requestRef.current = null;
    setState({ status: "cancelled", mode: state.mode, request: state.request });
    resultsHeading.current?.focus();
  }

  const busy = state.status === "loading";
  const fieldError = (name: keyof FormValues) => formError?.fields.includes(name) ?? false;

  return (
    <main>
      <a className="skip-link" href="#search-heading">Skip to search</a>
      <header className="site-header">
        <a className="brand" href="/" aria-label="Hell Strip Identifier home">
          <span className="brand__mark" aria-hidden="true">H</span>
          <span>Hell Strip Identifier</span>
        </a>
        <span className="status-pill"><span aria-hidden="true" /> Local preview</span>
      </header>

      <section className="hero">
        <div>
          <h1>Find candidate planting strips.</h1>
          <p className="hero__copy">Explore a small area of aerial imagery, select a candidate, and discover locally native plants.</p>
        </div>
        <aside className="limit-note">
          <strong>Search limit</strong>
          <span>500 m longest side · 0.25 km² area</span>
        </aside>
      </section>

      <section className="workspace">
        <form className="search-panel" onSubmit={handleSubmit} ref={formRef} aria-labelledby="search-heading">
          <div className="panel-heading search-panel__heading">
            <div>
              <h2 id="search-heading" tabIndex={-1}>Define the bounds</h2>
              <p>Coordinates use EPSG:4326 decimal degrees.</p>
            </div>
            <button type="button" className="secondary-button reset-bounds" disabled={busy} onClick={() => { setValues(INITIAL_VALUES); setFormError(null); }}>Reset to pilot bounds</button>
          </div>
          <div className="search-fields">
            <div className="coordinate-grid">
              {COORDINATES.map((name) => (
                <label key={name}>
                  <span>{name}</span>
                  <input
                    inputMode="decimal" name={name} value={values[name]}
                    aria-invalid={fieldError(name) || undefined}
                    aria-describedby={fieldError(name) ? "search-field-error" : undefined}
                    onChange={(event) => updateValue(name, event.target.value)}
                  />
                </label>
              ))}
            </div>
            <label className="year-field">
              <span>Acquisition year <small>optional</small></span>
              <input
                inputMode="numeric" name="year" value={values.year} placeholder="Most recent available"
                aria-invalid={fieldError("year") || undefined}
                aria-describedby={fieldError("year") ? "search-field-error" : undefined}
                onChange={(event) => updateValue("year", event.target.value)}
              />
            </label>
          </div>
          {formError && (
            <div className="form-error" role="alert" id="search-field-error">
              <strong>Check the search area</strong><p>{formError.message}</p>
            </div>
          )}
          <div className="search-actions">
            <button disabled={busy} type="submit" value="detection">
              {busy && state.mode === "detection" ? "Finding strips…" : "Find candidate strips"}
            </button>
            <button className="secondary-button" disabled={busy} type="submit" value="imagery">
              {busy && state.mode === "imagery" ? "Searching…" : "Search NAIP imagery"}
            </button>
            <p className="form-note">Invalid or oversized areas are rejected before imagery is accessed.</p>
          </div>
          <p className="form-note">Imagery searches send bounds to Planetary Computer. Selecting a strip sends its location to the US Census Geocoder.</p>
        </form>

        <section className="results-panel" aria-labelledby="results-heading">
          <div className="panel-heading">
            <h2 id="results-heading" ref={resultsHeading} tabIndex={-1}>Search results</h2>
          </div>
          {state.status !== "idle" && <SearchContext state={state} changed={!matchesRequest(values, state.request)} />}
          {state.status !== "success" ? (
            <SearchFeedback state={state} onCancel={cancelSearch} onRetry={retryLastSearch} onEdit={() => focusField()} />
          ) : state.mode === "detection" ? (
            <DetectionResult candidates={state.result} bbox={state.request.bbox} onRetrySearch={retryLastSearch} />
          ) : (
            <div className="result imagery-workspace">
              <FootprintMap footprint={state.result.footprint} />
              <section className="metadata" aria-labelledby="imagery-heading">
                <div className="metadata__heading">
                  <div>
                    <p className="eyebrow">Imagery selected</p>
                    <h3 id="imagery-heading">{state.result.item_id}</h3>
                  </div>
                  <span>Covered</span>
                </div>
                <dl>
                  <div><dt>Acquired (UTC)</dt><dd>{formatDate(state.result.acquired_at)}</dd></div>
                  <div><dt>Source CRS</dt><dd>{state.result.source_crs}</dd></div>
                  <div><dt>Clipped size</dt><dd>{state.result.width_px} × {state.result.height_px} px</dd></div>
                  <div><dt>Band order</dt><dd>{state.result.band_order.join(" · ")}</dd></div>
                </dl>
                <p className="candidate-note imagery-next-note">Find candidates within the same submitted bounds and acquisition year.</p>
                <button type="button" className="secondary-button" onClick={() => void runSearch("detection", state.request)}>Find strips in this area</button>
              </section>
            </div>
          )}
        </section>
      </section>
    </main>
  );
}
