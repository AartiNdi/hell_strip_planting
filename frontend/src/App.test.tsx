import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";
import type { CandidateCollection, ImageryPreview, PolygonGeometry } from "./api";
import type { PreviewStatus } from "./FootprintMap";
import { candidateFixture, previewFixture } from "./test/detectionFixture";

vi.mock("./FootprintMap", () => ({
  FootprintMap: ({
    footprint,
    candidates,
    preview,
    showImagery,
    showCandidatePolygons,
    onPreviewStatus,
    selectedId,
    onCandidateSelect,
  }: {
    footprint: PolygonGeometry;
    candidates?: CandidateCollection;
    preview?: ImageryPreview;
    showImagery?: boolean;
    showCandidatePolygons?: boolean;
    onPreviewStatus?: (status: PreviewStatus) => void;
    selectedId?: string | null;
    onCandidateSelect?: (id: string | null) => void;
  }) => (
    <div
      data-testid="footprint-map"
      data-selected={selectedId ?? ""}
      data-preview={preview?.item_id}
      data-show-imagery={showImagery}
      data-show-candidates={showCandidatePolygons}
    >
      {JSON.stringify(footprint)}
      {preview && (
        <>
          <button onClick={() => onPreviewStatus?.("ready")}>Simulate preview load</button>
          <button onClick={() => onPreviewStatus?.("error")}>Simulate preview error</button>
        </>
      )}
      {Boolean(candidates?.features.length) && (
        <>
          <button onClick={() => onCandidateSelect?.(candidates?.features[0].id ?? null)}>
            Click first map polygon
          </button>
          <button onClick={() => onCandidateSelect?.(null)}>Click map background</button>
        </>
      )}
    </div>
  ),
}));

const SUCCESS_RESPONSE = {
  item_id: "naip-2024-test",
  acquired_at: "2024-08-20T15:30:00Z",
  footprint: {
    type: "Polygon",
    coordinates: [
      [
        [-95.4115, 30.2165],
        [-95.4105, 30.2165],
        [-95.4105, 30.2175],
        [-95.4115, 30.2175],
        [-95.4115, 30.2165],
      ],
    ],
  },
  source_crs: "EPSG:26915",
  width_px: 111,
  height_px: 112,
  band_order: ["red", "green", "blue", "nir"],
};

function response(status: number, body: object): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: vi.fn().mockResolvedValue(body),
  } as unknown as Response;
}

function submit() {
  fireEvent.click(screen.getByRole("button", { name: /search naip imagery/i }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("imagery search", () => {
  it("rejects invalid coordinates before calling the API", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.change(screen.getByLabelText("west"), {
      target: { value: "not-a-number" },
    });
    submit();

    expect(await screen.findByText("Check the search area")).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("shows a loading state while the API request is pending", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise(() => undefined)));
    render(<App />);

    submit();

    expect(screen.getByText("Searching imagery…")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /searching/i })).toBeDisabled();
  });

  it("renders returned metadata and the footprint", async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(200, SUCCESS_RESPONSE));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    submit();

    expect(await screen.findByText("naip-2024-test")).toBeInTheDocument();
    expect(screen.getByText("EPSG:26915")).toBeInTheDocument();
    expect(screen.getByText("111 × 112 px")).toBeInTheDocument();
    expect(screen.getByTestId("footprint-map")).toHaveTextContent("Polygon");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/imagery/search",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          bbox: [-95.4115, 30.2165, -95.4105, 30.2175],
        }),
      }),
    );
  });

  it("shows the no-coverage state for a no_coverage response", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        response(404, {
          error: {
            code: "no_coverage",
            message: "No suitable imagery covers the requested area.",
            details: {},
          },
        }),
      ),
    );
    render(<App />);

    submit();

    expect(await screen.findByText("No imagery coverage")).toBeInTheDocument();
    expect(
      screen.getByText("No suitable imagery covers the requested area."),
    ).toBeInTheDocument();
  });

  it("shows invalid input returned by the API", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        response(422, {
          error: {
            code: "search_area_too_large",
            message: "Bounding box exceeds the accepted search-area limit.",
            details: {},
          },
        }),
      ),
    );
    render(<App />);

    submit();

    expect(await screen.findByText("Check the search area")).toBeInTheDocument();
    expect(
      screen.getByText("Bounding box exceeds the accepted search-area limit."),
    ).toBeInTheDocument();
  });

  it("shows the upstream-error state without provider details", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        response(502, {
          error: {
            code: "upstream_failure",
            message: "An upstream service could not complete the request.",
            details: { stage: "signing" },
          },
        }),
      ),
    );
    render(<App />);

    submit();

    expect(
      await screen.findByText("Imagery service unavailable"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Imagery could not be loaded. Check the API and try again."),
    ).toBeInTheDocument();
    expect(screen.queryByText("signing")).not.toBeInTheDocument();
  });

  it("shows the upstream-error state when the API cannot be reached", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("network")));
    render(<App />);

    submit();

    await waitFor(() =>
      expect(screen.getByText("Imagery service unavailable")).toBeInTheDocument(),
    );
  });
});

describe("candidate search", () => {
  function detect() {
    fireEvent.click(screen.getByRole("button", { name: "Find candidate strips" }));
  }

  it("shows loading then distinguishes an empty result from missing imagery", async () => {
    let resolveSearch!: (result: Response) => void;
    const pending = new Promise<Response>((resolve) => {
      resolveSearch = resolve;
    });
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(pending));
    render(<App />);

    detect();

    expect(screen.getByText("Finding candidate strips…")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Finding strips…" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Search NAIP imagery" })).toBeDisabled();

    resolveSearch(response(200, { type: "FeatureCollection", features: [], preview: previewFixture }));
    expect(await screen.findByText("No candidate strips found")).toBeInTheDocument();
    expect(screen.getByTestId("footprint-map")).toHaveAttribute("data-preview", previewFixture.item_id);
    expect(screen.queryByText("No imagery coverage")).not.toBeInTheDocument();
  });

  it("posts the submitted bounds and year, then synchronizes map and list selection", async () => {
    const fetchMock = vi.fn().mockResolvedValue(response(200, {
      ...candidateFixture, preview: previewFixture,
    }));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.change(screen.getByLabelText("west"), { target: { value: "-95.4116" } });
    fireEvent.change(screen.getByLabelText(/acquisition year/i), { target: { value: "2024" } });
    detect();

    expect(await screen.findByText("2 candidate strips")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledExactlyOnceWith(
      "/api/areas/search?include_preview=true",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ bbox: [-95.4116, 30.2165, -95.4105, 30.2175], year: 2024 }),
      }),
    );
    const map = screen.getByTestId("footprint-map");
    expect(map).toHaveTextContent("[-95.4116,30.2165]");
    const first = screen.getByRole("button", { name: "strip-001" });
    const second = screen.getByRole("button", { name: "strip-002" });
    expect(first).toHaveAttribute("aria-pressed", "false");
    expect(second).toHaveAttribute("aria-pressed", "false");
    expect(screen.queryByText("Heuristic confidence")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Click first map polygon" }));
    expect(first).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("48.2 m²")).toBeInTheDocument();
    expect(screen.getByText("2.4 m")).toBeInTheDocument();
    expect(screen.getByText("0.72 on a 0–1 scale")).toBeInTheDocument();
    expect(screen.getByText(/raster-only detector/i)).toBeInTheDocument();

    fireEvent.click(second);
    expect(first).toHaveAttribute("aria-pressed", "false");
    expect(second).toHaveAttribute("aria-pressed", "true");
    expect(map).toHaveAttribute("data-selected", "strip-002");
    expect(screen.getByText("64 m²")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Click map background" }));
    expect(second).toHaveAttribute("aria-pressed", "false");
    expect(screen.queryByText("Heuristic confidence")).not.toBeInTheDocument();

    fireEvent.click(first);
    detect();
    const newFirst = await screen.findByRole("button", { name: "strip-001" });
    expect(newFirst).toHaveAttribute("aria-pressed", "false");
  });

  it("shows a detection error and keeps upstream details out of the page", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(response(502, {
        error: { code: "upstream_failure", message: "Provider failed", details: { stage: "signing" } },
      })),
    );
    render(<App />);

    detect();

    expect(await screen.findByText("Detection unavailable")).toBeInTheDocument();
    expect(screen.queryByText(/provider failed|signing/i)).not.toBeInTheDocument();
  });

  it("shows missing imagery separately from an empty candidate collection", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(response(404, {
        error: { code: "no_coverage", message: "No imagery for these bounds.", details: {} },
      })),
    );
    render(<App />);

    detect();

    expect(await screen.findByText("No imagery coverage")).toBeInTheDocument();
    expect(screen.queryByText("No candidate strips found")).not.toBeInTheDocument();
  });

  it("omits a blank year and permits retry after a network error", async () => {
    const fetchMock = vi.fn()
      .mockRejectedValueOnce(new TypeError("network"))
      .mockResolvedValueOnce(response(200, candidateFixture));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    detect();
    expect(await screen.findByText("Detection unavailable")).toBeInTheDocument();
    detect();

    expect(await screen.findByText("2 candidate strips")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/areas/search?include_preview=true",
      expect.objectContaining({
        body: JSON.stringify({ bbox: [-95.4115, 30.2165, -95.4105, 30.2175] }),
      }),
    );
  });

  it("shows the preview provenance and toggles both layers independently", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response(200, {
      ...candidateFixture, preview: previewFixture,
    })));
    render(<App />);
    detect();

    const imagery = await screen.findByRole("checkbox", { name: "NAIP imagery" });
    const polygons = screen.getByRole("checkbox", { name: "Candidate polygons" });
    const map = screen.getByTestId("footprint-map");
    expect(imagery).toBeChecked();
    expect(polygons).toBeChecked();
    expect(screen.getByText(/naip-preview-test/)).toBeInTheDocument();
    expect(screen.getByText("Loading aerial preview…")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Simulate preview load" }));
    expect(screen.queryByText("Loading aerial preview…")).not.toBeInTheDocument();

    fireEvent.click(imagery);
    expect(map).toHaveAttribute("data-show-imagery", "false");
    expect(map).toHaveAttribute("data-show-candidates", "true");
    fireEvent.click(polygons);
    fireEvent.click(imagery);
    expect(map).toHaveAttribute("data-show-imagery", "true");
    expect(map).toHaveAttribute("data-show-candidates", "false");

    fireEvent.click(screen.getByRole("button", { name: "Simulate preview error" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Aerial preview unavailable");
    expect(imagery).toBeDisabled();
  });

  it("preserves selectable candidates if a preview is absent", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response(200, candidateFixture)));
    render(<App />);
    detect();

    expect(await screen.findByRole("alert")).toHaveTextContent("Aerial preview unavailable");
    expect(screen.getByRole("checkbox", { name: "NAIP imagery" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "strip-001" }));
    expect(screen.getByText("48.2 m²")).toBeInTheDocument();
  });
});
