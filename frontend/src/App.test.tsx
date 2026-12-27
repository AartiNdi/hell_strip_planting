import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";
import type { CandidateCollection, ImageryPreview, PolygonGeometry } from "./api";
import type { PreviewStatus } from "./FootprintMap";
import { candidateFixture, previewFixture } from "./test/detectionFixture";
import { plantEmptyPage, plantFirstPage, plantLastPage } from "./test/plantFixture";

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
    expect(screen.getByLabelText("west")).toHaveFocus();
    expect(screen.getByLabelText("west")).toHaveAttribute("aria-invalid", "true");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("lets users reset and correct invalid bounds without sending a request", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    const year = screen.getByLabelText(/acquisition year/i);
    fireEvent.change(year, { target: { value: "2024.5" } });
    submit();
    expect(year).toHaveFocus();
    expect(year).toHaveAttribute("aria-describedby", "search-field-error");
    fireEvent.click(screen.getByRole("button", { name: "Reset to pilot bounds" }));
    expect(year).toHaveValue("");
    expect(year).not.toHaveAttribute("aria-invalid");
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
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

  it("gives an actionable error when successful HTTP status carries invalid imagery metadata", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response(200, { ...SUCCESS_RESPONSE, acquired_at: "invalid date" })));
    render(<App />);
    submit();
    expect(await screen.findByText("Imagery service unavailable")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Retry last search" })).toBeEnabled();
  });

  it("retries a non-JSON failure using the original area and year after the form changes", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: false, status: 503, json: async () => { throw new SyntaxError("html"); } })
      .mockResolvedValueOnce(response(200, SUCCESS_RESPONSE));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    fireEvent.change(screen.getByLabelText(/acquisition year/i), { target: { value: "2024" } });
    submit();
    expect(await screen.findByText("Imagery service unavailable")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/acquisition year/i), { target: { value: "2023" } });
    expect(screen.getByText(/Search inputs changed/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry last search" }));
    await screen.findByText("naip-2024-test");
    expect(fetchMock.mock.calls[1][1].body).toEqual(fetchMock.mock.calls[0][1].body);
    expect(screen.getByText(/Imagery search · 2024/)).toBeInTheDocument();
  });

  it("continues from imagery metadata to the candidate search using the submitted area", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce(response(200, SUCCESS_RESPONSE))
      .mockResolvedValueOnce(response(200, { ...candidateFixture, preview: previewFixture }));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    submit();
    await screen.findByText("naip-2024-test");
    fireEvent.change(screen.getByLabelText("west"), { target: { value: "-95.4116" } });
    fireEvent.click(screen.getByRole("button", { name: "Find strips in this area" }));
    await screen.findByText("2 candidate strips");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/areas/search?include_preview=true");
    expect(fetchMock.mock.calls[1][1].body).toEqual(fetchMock.mock.calls[0][1].body);
    expect(screen.getByText(/Search inputs changed/)).toBeInTheDocument();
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
    const fetchMock = vi.fn((path: string) => Promise.resolve(response(200,
      path.startsWith("/api/strips/")
        ? { ...plantFirstPage, strip_id: path.includes("strip-002") ? "strip-002" : "strip-001" }
        : { ...candidateFixture, preview: previewFixture },
    )));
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
    expect(await screen.findByText("prairie acacia")).toBeInTheDocument();
    const firstRequest = new URL(fetchMock.mock.calls[1][0], "http://localhost");
    expect(firstRequest.pathname).toBe("/api/strips/strip-001/plants");
    expect(Number(firstRequest.searchParams.get("longitude"))).toBeCloseTo(-95.41125, 8);
    expect(Number(firstRequest.searchParams.get("latitude"))).toBeCloseTo(30.21662, 8);
    expect(firstRequest.searchParams.get("offset")).toBe("0");

    fireEvent.click(second);
    expect(first).toHaveAttribute("aria-pressed", "false");
    expect(second).toHaveAttribute("aria-pressed", "true");
    expect(map).toHaveAttribute("data-selected", "strip-002");
    expect(screen.getByText("64 m²")).toBeInTheDocument();
    await screen.findByText("prairie acacia");
    const secondRequest = new URL(fetchMock.mock.calls[2][0], "http://localhost");
    expect(secondRequest.pathname).toBe("/api/strips/strip-002/plants");
    expect(Number(secondRequest.searchParams.get("longitude"))).toBeCloseTo(-95.41075, 8);
    expect(Number(secondRequest.searchParams.get("latitude"))).toBeCloseTo(30.21683, 8);

    fireEvent.click(screen.getByRole("button", { name: "Click map background" }));
    expect(second).toHaveAttribute("aria-pressed", "false");
    expect(screen.queryByText("Heuristic confidence")).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Native plant recommendations" })).not.toBeInTheDocument();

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

  it("cancels the pending search and ignores a late response after a new search", async () => {
    let finish!: (result: Response) => void;
    const fetchMock = vi.fn()
      .mockReturnValueOnce(new Promise<Response>((resolve) => { finish = resolve; }))
      .mockResolvedValueOnce(response(200, SUCCESS_RESPONSE));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);
    detect();
    expect(screen.getByRole("heading", { name: "Search results" })).toHaveFocus();
    const signal = fetchMock.mock.calls[0][1].signal as AbortSignal;
    fireEvent.click(screen.getByRole("button", { name: "Cancel search" }));
    expect(signal.aborted).toBe(true);
    expect(screen.getByText("Search cancelled")).toBeInTheDocument();
    submit();
    await screen.findByText("naip-2024-test");
    await act(async () => { finish(response(200, candidateFixture)); });
    expect(screen.queryByText("2 candidate strips")).not.toBeInTheDocument();
    expect(screen.getByText("naip-2024-test")).toBeInTheDocument();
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
    vi.stubGlobal("fetch", vi.fn((path: string) => Promise.resolve(response(200,
      path.startsWith("/api/strips/") ? plantFirstPage : candidateFixture,
    ))));
    render(<App />);
    detect();

    expect(await screen.findByRole("alert")).toHaveTextContent("Aerial preview unavailable");
    expect(screen.getByRole("checkbox", { name: "NAIP imagery" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "strip-001" }));
    expect(screen.getByText("48.2 m²")).toBeInTheDocument();
    expect(await screen.findByText("prairie acacia")).toBeInTheDocument();
  });
});

describe("plant recommendations", () => {
  function mockPlantRequests(handler: (url: URL, init?: RequestInit) => Promise<Response>) {
    const fetchMock = vi.fn((path: string, init?: RequestInit) => {
      if (path.startsWith("/api/strips/")) return handler(new URL(path, "http://localhost"), init);
      return Promise.resolve(response(200, { ...candidateFixture, preview: previewFixture }));
    });
    vi.stubGlobal("fetch", fetchMock);
    return fetchMock;
  }

  async function searchAndSelect() {
    render(<App />);
    fireEvent.click(screen.getByRole("button", { name: "Find candidate strips" }));
    fireEvent.click(await screen.findByRole("button", { name: "strip-001" }));
  }

  it("shows loading, location, attributes, explicit missing fields and source provenance", async () => {
    let finish!: (value: Response) => void;
    mockPlantRequests(() => new Promise((resolve) => { finish = resolve; }));
    await searchAndSelect();
    expect(screen.getByText("Loading native plants…")).toBeInTheDocument();

    finish(response(200, plantFirstPage));
    const panel = await screen.findByRole("region", { name: "Native plant recommendations" });
    await within(panel).findByText("Montgomery County, TX");
    expect(within(panel).getByText("9a")).toBeInTheDocument();
    expect(within(panel).getByText("Suitability for this particular planting strip has not been assessed.")).toBeInTheDocument();
    const [first, second] = Array.from(screen.getByRole("list", { name: "Eligible native plants" }).children) as HTMLElement[];
    expect(within(first).getByRole("heading", { name: "prairie acacia" })).toBeInTheDocument();
    expect(within(first).getAllByText("Not available")).toHaveLength(6);
    expect(within(second).getByText("winter bentgrass")).toBeInTheDocument();
    expect(within(second).getByText("1.067 m")).toBeInTheDocument();
    expect(within(second).getByText("Bunch")).toBeInTheDocument();
    expect(within(second).getAllByText("Not available")).toHaveLength(2);
    fireEvent.click(within(second).getByText("Plant sources"));
    expect(within(second).getByRole("link", { name: "Texas Department of Agriculture" })).toHaveAttribute(
      "href", "https://texasagriculture.gov/Regulatory-Programs/Plant-Quality/Noxious-and-Invasive-Plants",
    );
    expect(within(second).getByRole("link", { name: "Texas Invasive Species Institute" })).toBeInTheDocument();
    expect(within(second).getByText("County native status confirmed")).toBeInTheDocument();
    expect(within(second).getByText("Scientific-name synonyms checked")).toBeInTheDocument();
    expect(within(panel).getByText("2 eligible plants shown")).toBeInTheDocument();
    expect(within(panel).getByText("10 of 22 native taxon records examined")).toBeInTheDocument();
  });

  it("continues across a screened-out page and appends the last eligible plants", async () => {
    const offsets: number[] = [];
    mockPlantRequests(async (url) => {
      const offset = Number(url.searchParams.get("offset"));
      offsets.push(offset);
      return response(200, offset === 0 ? plantFirstPage : offset === 10 ? plantEmptyPage : plantLastPage);
    });
    await searchAndSelect();
    await screen.findByText("prairie acacia");
    expect(screen.getByText("Excluded 8 (2 native status, 4 invasive status, 2 unresolved identity).")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Load more plants" }));
    expect(await screen.findByText("No eligible plants on this page. More native taxa remain to check.")).toBeInTheDocument();
    expect(screen.getByText("prairie acacia")).toBeInTheDocument();
    expect(screen.getByText("20 of 22 native taxon records examined")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Load more plants" }));
    expect(await screen.findByText("meadow garlic")).toBeInTheDocument();
    expect(screen.getByText("3 eligible plants shown")).toBeInTheDocument();
    expect(screen.getByText("22 of 22 native taxon records examined")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Load more plants" })).not.toBeInTheDocument();
    expect(offsets).toEqual([0, 10, 20]);
  });

  it("distinguishes a completed empty catalogue from an unavailable location", async () => {
    mockPlantRequests(async () => response(200, {
      ...plantFirstPage, source_total: 0, next_offset: null,
      omissions: { native_status: 0, invasive_status: 0, identity: 0 }, recommendations: [],
    }));
    await searchAndSelect();
    expect(await screen.findByText("No eligible native plants found in the checked county catalogue.")).toBeInTheDocument();
    expect(screen.queryByText("Plant recommendations unavailable")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Load more plants" })).not.toBeInTheDocument();
  });

  it("offers the next page even when the initial screened page is empty", async () => {
    mockPlantRequests(async (url) => response(200, Number(url.searchParams.get("offset")) === 0
      ? { ...plantEmptyPage, offset: 0, next_offset: 10, source_total: 11 }
      : {
          ...plantLastPage, offset: 10, source_total: 11,
          omissions: { native_status: 0, invasive_status: 0, identity: 0 },
          location: { ...plantLastPage.location, hardiness_zone: null },
          recommendations: [{ ...plantLastPage.recommendations[0], common_name: null }],
        },
    ));
    await searchAndSelect();
    expect(await screen.findByText("0 eligible plants shown")).toBeInTheDocument();
    expect(screen.getByText("No eligible plants on this page. More native taxa remain to check.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Load more plants" }));
    expect(await screen.findByRole("heading", { name: "Allium canadense L." })).toBeInTheDocument();
    expect(screen.getByText("1 eligible plant shown")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Load more plants" })).not.toBeInTheDocument();
  });

  it("shows the backend location coverage error without removing candidate details", async () => {
    mockPlantRequests(async () => response(404, {
      error: { code: "no_coverage", message: "Plant recommendations currently cover Texas counties only.", details: {} },
    }));
    await searchAndSelect();
    expect(await screen.findByText("Plant recommendations currently cover Texas counties only.")).toBeInTheDocument();
    expect(screen.getByText("48.2 m²")).toBeInTheDocument();
    expect(screen.queryByText("No eligible native plants found in the checked county catalogue.")).not.toBeInTheDocument();
  });

  it("shows an actionable upstream error and retries on the same page", async () => {
    const offsets: string[] = [];
    mockPlantRequests(async (url) => {
      offsets.push(url.searchParams.get("offset") ?? "");
      return offsets.length === 1
        ? response(502, { error: { code: "upstream_failure", message: "Provider failed", details: { stage: "tda_list", reason: "pdf_changed_or_invalid" } } })
        : response(200, plantFirstPage);
    });
    await searchAndSelect();
    expect(await screen.findByText("The Texas regulatory list could not be verified. The source needs review before plants can be recommended.")).toBeInTheDocument();
    expect(screen.queryByText("Provider failed")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry plant recommendations" }));
    expect(await screen.findByText("prairie acacia")).toBeInTheDocument();
    expect(offsets).toEqual(["0", "0"]);
  });

  it("retains loaded recommendations if a later page fails and retries that offset", async () => {
    const offsets: number[] = [];
    mockPlantRequests(async (url) => {
      const offset = Number(url.searchParams.get("offset"));
      offsets.push(offset);
      if (!offset) return response(200, plantFirstPage);
      if (offsets.length === 2) throw new TypeError("network");
      return response(200, plantEmptyPage);
    });
    await searchAndSelect();
    await screen.findByText("winter bentgrass");
    fireEvent.click(screen.getByRole("button", { name: "Load more plants" }));
    expect(await screen.findByText("Plant recommendations unavailable")).toBeInTheDocument();
    expect(screen.getByText("winter bentgrass")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry plant recommendations" }));
    expect(await screen.findByText("No eligible plants on this page. More native taxa remain to check.")).toBeInTheDocument();
    expect(offsets).toEqual([0, 10, 10]);
    expect(screen.getByText("2 eligible plants shown")).toBeInTheDocument();
  });

  it("cancels stale requests when switching candidates and ignores late responses", async () => {
    let finishFirst!: (value: Response) => void;
    let signal: AbortSignal | null | undefined;
    mockPlantRequests((url, init) => {
      if (url.pathname.includes("strip-001")) {
        signal = init?.signal;
        return new Promise((resolve) => { finishFirst = resolve; });
      }
      return Promise.resolve(response(200, {
        ...plantLastPage, strip_id: "strip-002", offset: 0, source_total: 1,
        omissions: { native_status: 0, invasive_status: 0, identity: 0 },
      }));
    });
    await searchAndSelect();
    expect(screen.getByText("Loading native plants…")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "strip-002" }));
    expect(await screen.findByText("meadow garlic")).toBeInTheDocument();
    expect(signal?.aborted).toBe(true);
    await act(async () => { finishFirst(response(200, plantFirstPage)); });
    expect(screen.queryByText("prairie acacia")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Click map background" }));
    expect(screen.queryByText("meadow garlic")).not.toBeInTheDocument();
  });

  it("clears selection and returns keyboard focus to candidate navigation", async () => {
    mockPlantRequests(async () => response(200, plantFirstPage));
    await searchAndSelect();
    await screen.findByText("prairie acacia");
    expect(screen.getByRole("link", { name: /View native plants/ })).toHaveAttribute("href", "#plants-heading");
    fireEvent.click(screen.getByRole("button", { name: "Clear selection" }));
    expect(screen.getByRole("heading", { name: "2 candidate strips" })).toHaveFocus();
    expect(screen.getByRole("button", { name: "strip-001" })).toHaveAttribute("aria-pressed", "false");
    expect(screen.queryByText("prairie acacia")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Native plants" })).toBeInTheDocument();
  });

  it("keeps loaded plants and the continuation control visible during pagination", async () => {
    let finish!: (value: Response) => void;
    mockPlantRequests((url) => Number(url.searchParams.get("offset")) === 0
      ? Promise.resolve(response(200, plantFirstPage))
      : new Promise((resolve) => { finish = resolve; }));
    await searchAndSelect();
    await screen.findByText("prairie acacia");
    const next = screen.getByRole("button", { name: "Load more plants" });
    fireEvent.click(next);
    expect(next).toBeDisabled();
    expect(screen.getByText("prairie acacia")).toBeInTheDocument();
    expect(screen.getByText("Checking more native plants…")).toBeInTheDocument();
    await act(async () => { finish(response(200, plantEmptyPage)); });
    expect(next).toBeEnabled();
    expect(screen.getByText("No eligible plants on this page. More native taxa remain to check.")).toBeInTheDocument();
  });

  it("cancels a pending request when a new search can reuse the same strip ID", async () => {
    let finish!: (value: Response) => void;
    let signal: AbortSignal | null | undefined;
    mockPlantRequests((_url, init) => {
      signal = init?.signal;
      return new Promise((resolve) => { finish = resolve; });
    });
    await searchAndSelect();
    expect(screen.getByText("Loading native plants…")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Find candidate strips" }));
    expect(await screen.findByRole("button", { name: "strip-001" })).toHaveAttribute("aria-pressed", "false");
    expect(signal?.aborted).toBe(true);
    await act(async () => { finish(response(200, plantFirstPage)); });
    expect(screen.queryByRole("heading", { name: "Native plant recommendations" })).not.toBeInTheDocument();
  });
});
