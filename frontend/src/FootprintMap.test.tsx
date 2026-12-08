import { act, render } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { FootprintMap } from "./FootprintMap";

const mocks = vi.hoisted(() => {
  const state: { loadHandler?: () => void; loaded: boolean } = {
    loaded: false,
  };
  const map = {
    once: vi.fn((_event: string, handler: () => void) => {
      state.loadHandler = handler;
    }),
    loaded: vi.fn(() => state.loaded),
    getSource: vi.fn(() => undefined),
    addSource: vi.fn(),
    addLayer: vi.fn(),
    fitBounds: vi.fn(),
    remove: vi.fn(),
  };
  const MapConstructor = vi.fn(function (options: unknown) {
    void options;
    return map;
  });
  return { MapConstructor, map, state };
});

vi.mock("maplibre-gl", () => ({
  Map: mocks.MapConstructor,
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
  mocks.state.loadHandler = undefined;
  mocks.state.loaded = false;
  vi.clearAllMocks();
});

describe("FootprintMap", () => {
  it("uses a provider-free style and draws the returned footprint", () => {
    const view = render(<FootprintMap footprint={footprint} />);

    const options = mocks.MapConstructor.mock.calls[0][0] as {
      style: { sources: object; layers: object[] };
    };
    expect(options.style.sources).toEqual({});
    expect(options.style.layers).toEqual([
      expect.objectContaining({ type: "background" }),
    ]);

    act(() => {
      mocks.state.loaded = true;
      mocks.state.loadHandler?.();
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

    view.unmount();
    expect(mocks.map.remove).toHaveBeenCalled();
  });
});
