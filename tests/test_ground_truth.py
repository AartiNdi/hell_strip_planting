"""Offline structural and spatial validation of the pilot annotation dataset."""

import json
from itertools import combinations, pairwise
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from rasterio.enums import MergeAlg
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from rasterio.warp import transform, transform_bounds, transform_geom

from hell_strip_planting.contracts import (
    BoundingBox,
    PolygonGeometry,
    enforce_search_area_cap,
)

DATA = Path(__file__).resolve().parents[1] / "data" / "ground_truth"
MANIFEST = json.loads((DATA / "manifest.json").read_text())
APPROVED_BOUNDS = {
    "lake-day": [-95.4738, 30.2707, -95.4716, 30.2727],
    "graystone": [-95.4975, 30.3399, -95.4953, 30.3419],
    "woodloch": [-95.4115, 30.2165, -95.4105, 30.2175],
}
ROLES = {"strip", "review_area", "uncertain_area"}
Point = tuple[float, float]


def _cross(a: Point, b: Point, c: Point) -> float:
    """Signed cross product in a metre-based projected CRS."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _on_segment(a: Point, b: Point, p: Point) -> bool:
    return (
        abs(_cross(a, b, p)) < 1e-6
        and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
        and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    )


def _intersect(a: Point, b: Point, c: Point, d: Point) -> bool:
    ab_c, ab_d = _cross(a, b, c), _cross(a, b, d)
    cd_a, cd_b = _cross(c, d, a), _cross(c, d, b)
    return (ab_c * ab_d < 0 and cd_a * cd_b < 0) or any(
        (
            _on_segment(a, b, c),
            _on_segment(a, b, d),
            _on_segment(c, d, a),
            _on_segment(c, d, b),
        )
    )


def test_ground_truth_manifest_covers_approved_pilots() -> None:
    assert MANIFEST["coordinate_reference_system"] == "EPSG:4326"
    assert MANIFEST["source"]["acquired_date"] == "2024-10-13"
    assert MANIFEST["source"]["source_resolution_m"] == 0.6
    assert MANIFEST["review_status"] in {"pending_human_review", "accepted"}
    assert {
        block["id"]: block["bounds_epsg4326"] for block in MANIFEST["blocks"]
    } == APPROVED_BOUNDS
    assert len(MANIFEST["blocks"]) == len(APPROVED_BOUNDS)
    for block in MANIFEST["blocks"]:
        assert block["county_fips"] == "48339"
        assert block["usda_tile_name"] == block[
            "planetary_computer_item_id"
        ].removeprefix("tx_")
        assert block["planetary_computer_item_id"].endswith("_20241013")
        assert all(value > 0 for value in block["source_view_pixels"])
        assert len(block["source_view_sha256"]) == 64
        assert block["source_view_extent_epsg3857"] == pytest.approx(
            transform_bounds("EPSG:4326", "EPSG:3857", *block["bounds_epsg4326"]),
            rel=0,
            abs=0.01,
        )
    ids = [
        feature["id"]
        for block in MANIFEST["blocks"]
        for feature in json.loads((DATA / block["geojson"]).read_text())["features"]
    ]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("block", MANIFEST["blocks"], ids=lambda b: b["id"])
def test_ground_truth_geojson_geometry(block: dict[str, Any]) -> None:
    collection = json.loads((DATA / block["geojson"]).read_text())
    bounds = BoundingBox.model_validate(block["bounds_epsg4326"])
    enforce_search_area_cap(bounds)
    assert collection["type"] == "FeatureCollection"
    assert collection["bbox"] == list(bounds.root)
    assert "crs" not in collection  # RFC 7946 fixes GeoJSON CRS to WGS 84.
    assert collection["features"]
    for feature in collection["features"]:
        assert feature["type"] == "Feature"
        properties = feature["properties"]
        assert properties["role"] in ROLES
        assert properties["review_status"] == MANIFEST["review_status"]
        assert properties["note"].strip()
        geometry = feature["geometry"]
        parts = (
            geometry["coordinates"]
            if geometry["type"] == "MultiPolygon"
            else [geometry["coordinates"]]
        )
        assert geometry["type"] in {"Polygon", "MultiPolygon"}
        assert parts
        for part in parts:
            _check_polygon(part, bounds, feature["id"])


def _check_polygon(
    coordinates: list[Any], bounds: BoundingBox, feature_id: str
) -> None:
    geometry = PolygonGeometry.model_validate(
        {"type": "Polygon", "coordinates": coordinates}
    )
    assert len(geometry.coordinates) == 1  # All reviewed labels have simple rings.
    ring = geometry.coordinates[0]
    assert len(set(ring[:-1])) == len(ring) - 1
    for lon, lat in ring:
        assert bounds.west - 1e-8 <= lon <= bounds.east + 1e-8
        assert bounds.south - 1e-8 <= lat <= bounds.north + 1e-8

    lons, lats = zip(*ring, strict=True)
    xs, ys = transform("EPSG:4326", "EPSG:26915", list(lons), list(lats))
    vertices = list(zip(xs, ys, strict=True))
    # Exterior rings have positive area and counterclockwise orientation.
    origin = vertices[0]
    assert sum(_cross(origin, a, b) for a, b in pairwise(vertices)) > 0
    edges = list(pairwise(vertices))
    for (i, (a, b)), (j, (c, d)) in combinations(enumerate(edges), 2):
        if j == i + 1 or (i == 0 and j == len(edges) - 1):
            continue
        assert not _intersect(a, b, c, d), feature_id


@pytest.mark.parametrize("block", MANIFEST["blocks"], ids=lambda b: b["id"])
def test_ground_truth_masks(block: dict[str, Any]) -> None:
    collection = json.loads((DATA / block["geojson"]).read_text())
    width, height = block["source_view_pixels"]
    # Four-times oversampling catches small coverage errors in the draft polygons.
    shape = (height * 4, width * 4)
    grid = from_bounds(*block["source_view_extent_epsg3857"], shape[1], shape[0])
    masks = {}
    for role in ROLES:
        shapes = [
            (transform_geom("EPSG:4326", "EPSG:3857", feature["geometry"]), 1)
            for feature in collection["features"]
            if feature["properties"]["role"] == role
        ]
        masks[role] = (
            rasterize(
                shapes,
                out_shape=shape,
                transform=grid,
                merge_alg=MergeAlg.add,
                dtype="uint8",
            )
            if shapes
            else np.zeros(shape, dtype=np.uint8)
        )
    scored = (masks["review_area"] > 0) & (masks["uncertain_area"] == 0)
    assert scored.any()
    assert masks["strip"].max() <= 1  # Target polygons must not double count.
    assert not ((masks["strip"] > 0) & ~scored).any()
