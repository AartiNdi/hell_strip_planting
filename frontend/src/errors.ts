import { ApiError } from "./api";

export type ErrorContext = "imagery" | "detection" | "plants";

export interface UiError {
  kind: "invalid-input" | "no-coverage" | "upstream-error";
  title: string;
  message: string;
  retryable: boolean;
}

const PROVIDER_LABELS: Record<string, string> = {
  county_lookup: "The US Census county lookup",
  rootfast_county: "The Rootfast county catalogue",
  rootfast_detail: "The Rootfast plant detail service",
  rootfast_synonyms: "The Rootfast scientific-name check",
  tda_list: "The Texas Department of Agriculture list check",
  tisi_list: "The Texas Invasive Species Institute list check",
};

/** Map the shared API error envelope to actionable UI messages, without raw upstream details. */
export function describeApiError(error: unknown, context: ErrorContext): UiError {
  const plant = context === "plants";
  const title = plant ? "Plant recommendations unavailable" :
    context === "detection" ? "Detection unavailable" : "Imagery service unavailable";
  if (error instanceof ApiError) {
    if (error.code === "no_coverage") {
      return {
        kind: "no-coverage", title: plant ? title : "No imagery coverage",
        message: error.message, retryable: false,
      };
    }
    if (error.code === "invalid_request" || error.code === "search_area_too_large") {
      return {
        kind: "invalid-input", title: plant ? title : "Check the search area",
        message: error.message, retryable: false,
      };
    }
    if (plant) {
      const stage = error.details.stage;
      if (stage === "tda_list" && error.details.reason === "pdf_changed_or_invalid") {
        return {
          kind: "upstream-error", title, retryable: true,
          message: "The Texas regulatory list could not be verified. The source needs review before plants can be recommended.",
        };
      }
      if (typeof stage === "string" && Object.hasOwn(PROVIDER_LABELS, stage)) {
        return {
          kind: "upstream-error", title, retryable: true,
          message: `${PROVIDER_LABELS[stage]} could not be completed. Try again.`,
        };
      }
    }
  }
  const message = plant ? "Plant recommendations could not be loaded. Check the API and try again." :
    context === "detection" ? "Candidate strips or the aerial preview could not be loaded. Check the API and try again." :
      "Imagery could not be loaded. Check the API and try again.";
  return { kind: "upstream-error", title, message, retryable: true };
}
