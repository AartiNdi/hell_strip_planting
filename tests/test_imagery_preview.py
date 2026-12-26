from base64 import b64decode
from datetime import UTC, datetime

import numpy as np
import pytest
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds, from_origin, rowcol
from rasterio.warp import transform

from hell_strip_planting.detection import detect_candidates
from hell_strip_planting.imagery import ClippedImagery, ImageryItem, ImageryResult
from hell_strip_planting.imagery.preview import (
    MAX_PREVIEW_SIDE_PX,
    ImageryPreviewError,
    build_imagery_preview,
)

pytestmark = pytest.mark.filterwarnings(
    "ignore:Dataset has no geotransform: rasterio.errors.NotGeoreferencedWarning"
)


def _result(image: ClippedImagery) -> ImageryResult:
    return ImageryResult(
        item=ImageryItem(
            item_id="synthetic",
            acquired_at=datetime(2024, 1, 1, tzinfo=UTC),
            bbox=(-95.42, 30.21, -95.41, 30.22),
            asset_href="https://example.invalid/private?token=secret",
        ),
        image=image,
    )


def _read_png(png_base64: str) -> np.ndarray:
    # The image corners travel in the JSON contract rather than in the PNG.
    with MemoryFile(b64decode(png_base64)) as memory, memory.open() as dataset:
        assert dataset.driver == "PNG"
        return dataset.read()


def test_preview_preserves_rgb_and_aligns_with_detector_geometry() -> None:
    pixels = np.zeros((4, 20, 24), dtype=np.uint8)
    pixels[:] = np.array([200, 100, 90, 100])[:, None, None]
    pixels[:, 5:8, 2:18] = np.array([50, 140, 70, 200])[:, None, None]
    image = ClippedImagery(
        pixels=pixels,
        crs="EPSG:26915",
        transform=tuple(from_origin(270_000, 3_346_000, 1, 1))[:6],
        band_order=("red", "green", "blue", "nir"),
        nodata=None,
    )
    preview = build_imagery_preview(_result(image))
    candidate = detect_candidates(image).features[0]
    rendered = _read_png(preview.png_base64)
    assert rendered.shape == (4, preview.height_px, preview.width_px)
    assert preview.item_id == "synthetic"
    assert preview.acquired_at == datetime(2024, 1, 1, tzinfo=UTC)
    assert "token" not in preview.model_dump_json()

    nw, ne, se, sw = preview.coordinates
    assert nw[0] == pytest.approx(sw[0])
    assert ne[0] == pytest.approx(se[0])
    assert nw[1] == pytest.approx(ne[1])
    assert sw[1] == pytest.approx(se[1])
    assert nw[0] < ne[0] and nw[1] > sw[1]

    x, y = transform("EPSG:4326", "EPSG:3857", [sw[0], ne[0]], [sw[1], ne[1]])
    destination = from_bounds(
        x[0], y[0], x[1], y[1], preview.width_px, preview.height_px
    )
    vertices = candidate.geometry.coordinates[0][:-1]
    longitude = sum(p[0] for p in vertices) / len(vertices)
    latitude = sum(p[1] for p in vertices) / len(vertices)
    cx, cy = transform("EPSG:4326", "EPSG:3857", [longitude], [latitude])
    row, col = rowcol(destination, cx[0], cy[0])
    assert rendered[:, row, col].tolist() == [50, 140, 70, 255]
    assert np.any(
        np.all(rendered == np.array([200, 100, 90, 255])[:, None, None], axis=0)
    )


def test_preview_limits_size_and_preserves_transparency_and_band_order() -> None:
    pixels = np.zeros((4, 500, 2_000), dtype=np.uint8)
    pixels[:, :, :1_000] = np.array([80, 120, 250, 40])[:, None, None]
    image = ClippedImagery(
        pixels=pixels,
        crs="EPSG:3857",
        transform=tuple(from_origin(-10_000_000, 3_500_000, 0.25, 0.25))[:6],
        band_order=("blue", "green", "nir", "red"),
        nodata=0,
    )
    preview = build_imagery_preview(_result(image))
    assert preview.width_px == MAX_PREVIEW_SIDE_PX
    assert preview.height_px == MAX_PREVIEW_SIDE_PX // 4
    rendered = _read_png(preview.png_base64)
    assert rendered[:, 30, 30].tolist() == [40, 120, 80, 255]
    assert rendered[3, 30, -30] == 0


def test_preview_missing_rgb_band_is_a_safe_error() -> None:
    image = ClippedImagery(
        pixels=np.ones((2, 4, 4), dtype=np.uint8),
        crs="EPSG:3857",
        transform=(1, 0, 0, 0, -1, 0),
        band_order=("red", "green"),
        nodata=None,
    )
    with pytest.raises(ImageryPreviewError, match="could not be rendered"):
        build_imagery_preview(_result(image))
