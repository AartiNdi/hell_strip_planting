import { act, fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { FootprintMap } from "./FootprintMap";
import { candidateFixture, previewFixture } from "./test/detectionFixture";

const mocks = vi.hoisted(() => {
  type ClickHandler = (event: { point: [number, number] }) => void;
  const styleLoadHandlers = new Set<() => void>();
  const clickHandlers = new Set<ClickHandler>();
  const dataHandlers = new Set<(event: { sourceId: string; sourceDataType: string }) => void>();
  const errorHandlers = new Set<(event: { sourceId: string }) => void>();
  const layerIds = new Set<string>();
  const map = {
    once: vi.fn((event: string, handler: () => void) => {
      if (event === "style.load") styleLoadHandlers.add(handler);
    }),
    on: vi.fn((event: string, handler: unknown) => {
      if (event === "click") clickHandlers.add(handler as ClickHandler);
      if (event === "sourcedata") dataHandlers.add(handler as (event: { sourceId: string; sourceDataType: string }) => void);
      if (event === "error") errorHandlers.add(handler as (event: { sourceId: string }) => void);
    }),
    getLayer: vi.fn((id: string) => layerIds.has(id)),
    addSource: vi.fn(),
    addLayer: vi.fn((layer: { id: string }) => layerIds.add(layer.id)),
    queryRenderedFeatures: vi.fn<() => { properties: { candidate_id: string } }[]>(),
    setFilter: vi.fn((id: string) => {
      if (!layerIds.has(id)) throw new Error(`Layer ${id} does not exist`);
    }),
    setLayoutProperty: vi.fn((id: string) => {
      if (!layerIds.has(id)) throw new Error(`Layer ${id} does not exist`);
    }),
    fitBounds: vi.fn(),
    getCanvas: vi.fn(() => document.createElement("canvas")),
    zoomIn: vi.fn(),
    zoomOut: vi.fn(),
    remove: vi.fn(),
  };
  const MapConstructor = vi.fn(function (options: unknown) {
    void options;
    return map;
  });
  return { MapConstructor, map, styleLoadHandlers, clickHandlers, dataHandlers, errorHandlers, layerIds, setWorkerUrl: vi.fn() };
});

vi.mock("maplibre-gl", () => ({
  Map: mocks.MapConstructor,
  setWorkerUrl: mocks.setWorkerUrl,
}));
vi.mock("maplibre-gl/dist/maplibre-gl-worker.mjs?url", () => ({
  default: "/assets/maplibre-gl-worker.mjs",
}));

const footprint = {
  type: "Polygon" as const,
  coordinates: [
    [
      [-95.4115, 30.2165] as [number, number],
      [-95.4105, 30.2165] as [number, number],
      [-95.4105, 30.2175] as [number, number],
      [-95.4115, 30.2175] as [number, number],
      [-95.4115, 30.2165] as [number, number],
    ],
  ],
};

beforeEach(() => {
  mocks.styleLoadHandlers.clear();
  mocks.clickHandlers.clear();
  mocks.dataHandlers.clear();
  mocks.errorHandlers.clear();
  mocks.layerIds.clear();
  vi.clearAllMocks();
});

describe("FootprintMap", () => {
  it("uses a provider-free style and draws the returned footprint", () => {
    const view = render(<FootprintMap footprint={footprint} />);

    expect(mocks.setWorkerUrl).toHaveBeenCalledWith("/assets/maplibre-gl-worker.mjs");
    expect(mocks.setWorkerUrl.mock.invocationCallOrder[0]).toBeLessThan(
      mocks.MapConstructor.mock.invocationCallOrder[0],
    );
    const options = mocks.MapConstructor.mock.calls[0][0] as {
      style: { sources: object; layers: object[] };
    };
    expect(options.style.sources).toEqual({});
    expect(options.style.layers).toEqual([
      expect.objectContaining({ type: "background" }),
    ]);

    act(() => {
      mocks.styleLoadHandlers.forEach((handler) => handler());
    });

    expect(mocks.map.addSource).toHaveBeenCalledWith(
      "imagery-footprint",
      expect.objectContaining({ type: "geojson" }),
    );
    expect(mocks.map.addLayer).toHaveBeenCalledTimes(2);
    expect(mocks.map.fitBounds).toHaveBeenCalledWith(
      [
        [-95.4115, 30.2165],
        [-95.4105, 30.2175],
      ],
      expect.objectContaining({ duration: 0 }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Zoom in" }));
    fireEvent.click(screen.getByRole("button", { name: "Zoom out" }));
    fireEvent.click(screen.getByRole("button", { name: "Fit area" }));
    expect(mocks.map.zoomIn).toHaveBeenCalledWith({ duration: 0 });
    expect(mocks.map.zoomOut).toHaveBeenCalledWith({ duration: 0 });
    expect(mocks.map.fitBounds).toHaveBeenCalledTimes(2);

    view.unmount();
    expect(mocks.map.remove).toHaveBeenCalled();
  });

  it("allows retry after the WebGL map fails to initialize", async () => {
    mocks.MapConstructor.mockImplementationOnce(function () { throw new Error("No WebGL"); });
    render(<FootprintMap footprint={footprint} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Map unavailable");
    expect(screen.getByRole("button", { name: "Zoom in" })).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: "Retry map" }));
    act(() => mocks.styleLoadHandlers.forEach((handler) => handler()));
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Zoom in" })).toBeEnabled();
  });

  it("draws the GeoJSON, selects clicked candidates, and updates highlighting without refitting", () => {
    const onCandidateSelect = vi.fn();
    const props = { footprint, candidates: candidateFixture, onCandidateSelect };
    const view = render(<FootprintMap {...props} selectedId={null} />);

    // A list selection can arrive before the map's style has loaded.
    view.rerender(<FootprintMap {...props} selectedId="strip-001" />);
    expect(mocks.map.setFilter).not.toHaveBeenCalled();
    act(() => mocks.styleLoadHandlers.forEach((handler) => handler()));

    expect(mocks.map.addSource).toHaveBeenCalledWith("strip-candidates", {
      type: "geojson",
      data: {
        type: "FeatureCollection",
        features: candidateFixture.features.map((candidate) => ({
          ...candidate,
          properties: { ...candidate.properties, candidate_id: candidate.id },
        })),
      },
    });
    expect(mocks.map.addLayer).toHaveBeenCalledWith(expect.objectContaining({
      id: "strip-candidates-fill", type: "fill", source: "strip-candidates",
    }));
    expect(mocks.map.setFilter).toHaveBeenLastCalledWith(
      "strip-candidate-selected", ["==", ["get", "candidate_id"], "strip-001"],
    );

    mocks.map.queryRenderedFeatures.mockReturnValueOnce([{ properties: { candidate_id: "strip-002" } }]);
    act(() => mocks.clickHandlers.forEach((handler) => handler({ point: [10, 20] })));
    expect(mocks.map.queryRenderedFeatures).toHaveBeenCalledWith(
      [10, 20], { layers: ["strip-candidates-fill"] },
    );
    expect(onCandidateSelect).toHaveBeenLastCalledWith("strip-002");

    view.rerender(<FootprintMap {...props} selectedId="strip-002" />);
    expect(mocks.map.setFilter).toHaveBeenLastCalledWith(
      "strip-candidate-selected", ["==", ["get", "candidate_id"], "strip-002"],
    );
    expect(mocks.MapConstructor).toHaveBeenCalledTimes(1);
    expect(mocks.map.fitBounds).toHaveBeenCalledTimes(1);

    mocks.map.queryRenderedFeatures.mockReturnValueOnce([]);
    act(() => mocks.clickHandlers.forEach((handler) => handler({ point: [0, 0] })));
    expect(onCandidateSelect).toHaveBeenLastCalledWith(null);
    view.rerender(<FootprintMap {...props} selectedId={null} />);
    expect(mocks.map.setFilter).toHaveBeenLastCalledWith(
      "strip-candidate-selected", ["==", ["get", "candidate_id"], ""],
    );
  });

  it("layers the georeferenced image below polygons and toggles visibility without recreating the map", () => {
    const onPreviewStatus = vi.fn();
    const props = {
      footprint, candidates: candidateFixture, preview: previewFixture, onPreviewStatus,
    };
    const view = render(<FootprintMap {...props} />);
    view.rerender(<FootprintMap {...props} showImagery={false} />);
    act(() => mocks.styleLoadHandlers.forEach((handler) => handler()));

    expect(mocks.map.addSource).toHaveBeenCalledWith("naip-preview", {
      type: "image",
      url: `data:image/png;base64,${previewFixture.png_base64}`,
      coordinates: previewFixture.coordinates,
    });
    expect([...mocks.layerIds]).toEqual([
      "naip-preview", "imagery-footprint-fill", "imagery-footprint-line",
      "strip-candidates-fill", "strip-candidate-selected",
    ]);
    expect(mocks.map.setLayoutProperty).toHaveBeenCalledWith("naip-preview", "visibility", "none");
    expect(onPreviewStatus).toHaveBeenCalledWith("loading");
    act(() => mocks.dataHandlers.forEach((handler) => handler({
      sourceId: "naip-preview", sourceDataType: "metadata",
    })));
    expect(onPreviewStatus).toHaveBeenLastCalledWith("ready");

    view.rerender(<FootprintMap {...props} showCandidatePolygons={false} />);
    expect(mocks.map.setLayoutProperty).toHaveBeenCalledWith("naip-preview", "visibility", "visible");
    expect(mocks.map.setLayoutProperty).toHaveBeenCalledWith("strip-candidates-fill", "visibility", "none");
    expect(mocks.map.setLayoutProperty).toHaveBeenCalledWith("strip-candidate-selected", "visibility", "none");
    expect(mocks.MapConstructor).toHaveBeenCalledTimes(1);
    expect(mocks.map.fitBounds).toHaveBeenCalledTimes(1);

    act(() => mocks.errorHandlers.forEach((handler) => handler({ sourceId: "naip-preview" })));
    expect(onPreviewStatus).toHaveBeenLastCalledWith("error");
  });
});
