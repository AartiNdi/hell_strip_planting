import { useState, type FormEvent } from "react";

import {
  ImageryApiError,
  searchCandidates,
  searchImagery,
  type BoundingBox,
  type CandidateCollection,
  type ImagerySearchRequest,
  type ImagerySearchResponse,
} from "./api";
import { DetectionResult } from "./DetectionResult";
import { FootprintMap } from "./FootprintMap";

type SearchMode = "imagery" | "detection";

type SearchState =
  | { status: "idle" }
  | { status: "loading"; mode: SearchMode }
  | { status: "success"; mode: "imagery"; result: ImagerySearchResponse }
  | {
      status: "success";
      mode: "detection";
      result: CandidateCollection;
      bbox: BoundingBox;
    }
  | {
      status: "invalid-input" | "no-coverage" | "upstream-error" | "detection-error";
      message: string;
    };

interface FormValues {
  west: string;
  south: string;
  east: string;
  north: string;
  year: string;
}

const INITIAL_VALUES: FormValues = {
  west: "-95.4115",
  south: "30.2165",
  east: "-95.4105",
  north: "30.2175",
  year: "",
};

const COORDINATES: Array<keyof Omit<FormValues, "year">> = [
  "west",
  "south",
  "east",
  "north",
];

function parseRequest(values: FormValues): ImagerySearchRequest | string {
  const coordinates = COORDINATES.map((name) => Number(values[name]));
  if (
    COORDINATES.some((name) => values[name].trim() === "") ||
    coordinates.some((value) => !Number.isFinite(value))
  ) {
    return "Enter a number for every bounding-box coordinate.";
  }

  const [west, south, east, north] = coordinates as BoundingBox;
  if (west < -180 || east > 180 || south < -90 || north > 90) {
    return "Longitudes must be between −180 and 180, and latitudes between −90 and 90.";
  }
  if (west >= east || south >= north) {
    return "West must be less than east, and south must be less than north.";
  }

  const request: ImagerySearchRequest = { bbox: [west, south, east, north] };
  if (values.year.trim() !== "") {
    const year = Number(values.year);
    if (!Number.isInteger(year) || year < 1900 || year > 9999) {
      return "Year must be a whole number between 1900 and 9999.";
    }
    request.year = year;
  }
  return request;
}

function errorState(error: unknown, mode: SearchMode): SearchState {
  if (error instanceof ImageryApiError) {
    if (error.code === "no_coverage") {
      return { status: "no-coverage", message: error.message };
    }
    if (
      error.code === "invalid_request" ||
      error.code === "search_area_too_large"
    ) {
      return { status: "invalid-input", message: error.message };
    }
  }
  if (mode === "detection") {
    return {
      status: "detection-error",
      message: "Candidate strips or the aerial preview could not be loaded. Check the API and try again.",
    };
  }
  return {
    status: "upstream-error",
    message: "Imagery could not be loaded. Check the API and try again.",
  };
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

function EmptyState({ state }: { state: Exclude<SearchState, { status: "success" }> }) {
  if (state.status === "idle") {
    return (
      <div className="empty-state">
        <span aria-hidden="true" className="empty-state__mark">
          ↗
        </span>
        <h2>Choose a small search area</h2>
        <p>
          Submit a US bounding box to find candidate strips or inspect NAIP imagery
          metadata.
        </p>
      </div>
    );
  }

  if (state.status === "loading") {
    return (
      <div aria-live="polite" className="empty-state">
        <span aria-hidden="true" className="spinner" />
        <h2>
          {state.mode === "detection" ? "Finding candidate strips…" : "Searching imagery…"}
        </h2>
        <p>The service is finding coverage and reading the bounded raster window.</p>
      </div>
    );
  }

  const headings = {
    "invalid-input": "Check the search area",
    "no-coverage": "No imagery coverage",
    "upstream-error": "Imagery service unavailable",
    "detection-error": "Detection unavailable",
  } as const;

  return (
    <div aria-live="polite" className={`empty-state empty-state--${state.status}`}>
      <span aria-hidden="true" className="empty-state__mark">
        {state.status === "no-coverage" ? "○" : "!"}
      </span>
      <h2>{headings[state.status]}</h2>
      <p>{state.message}</p>
    </div>
  );
}

export function App() {
  const [values, setValues] = useState(INITIAL_VALUES);
  const [state, setState] = useState<SearchState>({ status: "idle" });

  function updateValue(name: keyof FormValues, value: string) {
    setValues((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (state.status === "loading") return;

    const submitter = (event.nativeEvent as SubmitEvent).submitter;
    const mode = submitter?.getAttribute("value") === "imagery"
      ? "imagery"
      : "detection";
    const request = parseRequest(values);
    if (typeof request === "string") {
      setState({ status: "invalid-input", message: request });
      return;
    }

    setState({ status: "loading", mode });
    try {
      if (mode === "detection") {
        const result = await searchCandidates(request);
        setState({ status: "success", mode, result, bbox: request.bbox });
      } else {
        const result = await searchImagery(request);
        setState({ status: "success", mode, result });
      }
    } catch (error) {
      setState(errorState(error, mode));
    }
  }

  return (
    <main>
      <header className="site-header">
        <a className="brand" href="/" aria-label="Hell Strip Identifier home">
          <span className="brand__mark" aria-hidden="true">
            H
          </span>
          <span>Hell Strip Identifier</span>
        </a>
        <span className="status-pill">
          <span aria-hidden="true" /> Local preview
        </span>
      </header>

      <section className="hero">
        <div>
          <h1>Find candidate planting strips.</h1>
          <p className="hero__copy">
            Enter a small bounding box to find candidate strips from aerial imagery
            or inspect the imagery available for that area.
          </p>
        </div>
        <aside className="limit-note">
          <strong>Search limit</strong>
          <span>500 m longest side</span>
          <span>0.25 km² total area</span>
        </aside>
      </section>

      <section className="workspace">
        <form className="search-panel" onSubmit={handleSubmit}>
          <div className="panel-heading">
            <div>
              <h2>Define the bounds</h2>
              <p>Coordinates use EPSG:4326 decimal degrees.</p>
            </div>
          </div>

          <div className="coordinate-grid">
            {COORDINATES.map((name) => (
              <label key={name}>
                <span>{name}</span>
                <input
                  inputMode="decimal"
                  name={name}
                  onChange={(event) => updateValue(name, event.target.value)}
                  value={values[name]}
                />
              </label>
            ))}
          </div>

          <label className="year-field">
            <span>Acquisition year <small>optional</small></span>
            <input
              inputMode="numeric"
              name="year"
              onChange={(event) => updateValue("year", event.target.value)}
              placeholder="Most recent available"
              value={values.year}
            />
          </label>

          <div className="search-actions">
            <button
              disabled={state.status === "loading"}
              type="submit"
              value="detection"
            >
              {state.status === "loading" && state.mode === "detection"
                ? "Finding strips…"
                : "Find candidate strips"}
            </button>
            <button
              className="secondary-button"
              disabled={state.status === "loading"}
              type="submit"
              value="imagery"
            >
              {state.status === "loading" && state.mode === "imagery"
                ? "Searching…"
                : "Search NAIP imagery"}
            </button>
          </div>
          <p className="form-note">
            Large or invalid areas are rejected before imagery is accessed.
          </p>
        </form>

        <div className="results-panel">
          <div className="panel-heading">
            <h2>Search results</h2>
          </div>

          {state.status !== "success" ? (
            <EmptyState state={state} />
          ) : state.mode === "detection" ? (
            <DetectionResult candidates={state.result} bbox={state.bbox} />
          ) : (
            <div className="result" aria-live="polite">
              <FootprintMap footprint={state.result.footprint} />
              <div className="metadata">
                <div className="metadata__heading">
                  <div>
                    <p className="eyebrow">Imagery selected</p>
                    <h3>{state.result.item_id}</h3>
                  </div>
                  <span>Covered</span>
                </div>
                <dl>
                  <div>
                    <dt>Acquired</dt>
                    <dd>{formatDate(state.result.acquired_at)}</dd>
                  </div>
                  <div>
                    <dt>Source CRS</dt>
                    <dd>{state.result.source_crs}</dd>
                  </div>
                  <div>
                    <dt>Clipped size</dt>
                    <dd>
                      {state.result.width_px} × {state.result.height_px} px
                    </dd>
                  </div>
                  <div>
                    <dt>Band order</dt>
                    <dd>{state.result.band_order.join(" · ")}</dd>
                  </div>
                </dl>
              </div>
            </div>
          )}
        </div>
      </section>
    </main>
  );
}
