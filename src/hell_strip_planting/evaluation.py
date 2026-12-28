"""Reproduce area-based detector metrics on the human-reviewed pilot windows."""

import argparse
import json
from math import ceil, floor
from pathlib import Path
from typing import Any

import numpy as np
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import transform_bounds, transform_geom

CRS = "EPSG:26915"
CELL_M = 0.6


def metrics(tp: int, fp: int, fn: int) -> dict[str, float | None]:
    """Calculate area-based scores, leaving zero-denominator values undefined."""

    def ratio(n: int, d: int) -> float | None:
        return n / d if d else None

    return {
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "iou": ratio(tp, tp + fp + fn),
    }


def evaluate_block(
    bounds: list[float],
    annotations: list[dict[str, Any]],
    predictions: list[dict[str, Any]],
) -> dict[str, Any]:
    """Measure predictions only within accepted, non-uncertain review windows."""
    west, south, east, north = bounds
    xmin, ymin, xmax, ymax = transform_bounds("EPSG:4326", CRS, *bounds)
    left, bottom = floor(xmin / CELL_M), floor(ymin / CELL_M)
    right, top = ceil(xmax / CELL_M), ceil(ymax / CELL_M)
    shape = (top - bottom, right - left)
    grid = from_origin(left * CELL_M, top * CELL_M, CELL_M, CELL_M)

    def mask(geometries: list[dict[str, Any]]) -> np.ndarray:
        if not geometries:
            return np.zeros(shape, dtype=bool)
        return rasterize(
            [transform_geom("EPSG:4326", CRS, g) for g in geometries],
            out_shape=shape,
            transform=grid,
            all_touched=False,
            dtype="uint8",
        ).astype(bool)

    def role(name: str) -> np.ndarray:
        return mask(
            [f["geometry"] for f in annotations if f["properties"]["role"] == name]
        )

    box = mask(
        [
            {
                "type": "Polygon",
                "coordinates": [
                    [
                        [west, south],
                        [east, south],
                        [east, north],
                        [west, north],
                        [west, south],
                    ]
                ],
            }
        ]
    )
    evaluated = box & role("review_area") & ~role("uncertain_area")
    truth = role("strip") & evaluated
    candidates = [mask([f["geometry"]]) & evaluated for f in predictions]
    predicted = (
        np.logical_or.reduce(candidates) if candidates else np.zeros(shape, dtype=bool)
    )
    tp = int(np.count_nonzero(truth & predicted))
    fp = int(np.count_nonzero(predicted & ~truth))
    fn = int(np.count_nonzero(truth & ~predicted))
    evaluated_cells = int(np.count_nonzero(evaluated))
    return {
        "box_cells": int(np.count_nonzero(box)),
        "evaluated_cells": evaluated_cells,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "prediction_count": len(predictions),
        "unscored_prediction_ids": [
            f["id"]
            for f, candidate in zip(predictions, candidates, strict=True)
            if not candidate.any()
        ],
        "metrics": metrics(tp, fp, fn),
    }


def main() -> None:
    """Evaluate saved prediction GeoJSON against the reviewed dataset."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("predictions", type=Path)
    args = parser.parse_args()
    manifest = json.loads((args.dataset / "manifest.json").read_text())
    if manifest["review_status"] != "accepted":
        raise ValueError("Ground-truth dataset requires human acceptance.")
    results = {}
    for block in manifest["blocks"]:
        annotations = json.loads((args.dataset / block["geojson"]).read_text())
        if any(
            f["properties"]["review_status"] != "accepted"
            for f in annotations["features"]
        ):
            raise ValueError("Ground-truth feature requires human acceptance.")
        predictions = json.loads(
            (args.predictions / f"{block['id']}-predictions.geojson").read_text()
        )
        provenance = predictions["provenance"]
        if (
            provenance["item_id"] != block["planetary_computer_item_id"]
            or provenance["bbox"] != block["bounds_epsg4326"]
        ):
            raise ValueError(f"Prediction provenance mismatch for {block['id']}")
        results[block["id"]] = evaluate_block(
            block["bounds_epsg4326"], annotations["features"], predictions["features"]
        )
    totals = {
        key: sum(result[key] for result in results.values())
        for key in (
            "box_cells",
            "evaluated_cells",
            "tp",
            "fp",
            "fn",
            "prediction_count",
        )
    }
    totals["metrics"] = metrics(totals["tp"], totals["fp"], totals["fn"])
    print(
        json.dumps(
            {"cell_area_m2": CELL_M**2, "blocks": results, "micro": totals}, indent=2
        )
    )


if __name__ == "__main__":
    main()
