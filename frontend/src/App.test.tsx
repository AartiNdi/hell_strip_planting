import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";

vi.mock("./FootprintMap", () => ({
  FootprintMap: ({ footprint }: { footprint: object }) => (
    <div data-testid="footprint-map">{JSON.stringify(footprint)}</div>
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
