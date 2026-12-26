"""Create a bounded, georeferenced browser preview of the detector's raster."""

from base64 import b64encode

import numpy as np
from rasterio.errors import RasterioError
from rasterio.io import MemoryFile
from rasterio.transform import Affine, array_bounds, from_bounds
from rasterio.warp import (
    Resampling,
    calculate_default_transform,
    reproject,
    transform,
    transform_bounds,
)

from hell_strip_planting.contracts import ImageryPreview
from hell_strip_planting.imagery.models import ImageryResult

PREVIEW_CRS = "EPSG:3857"
MAX_PREVIEW_SIDE_PX = 1024


class ImageryPreviewError(ValueError):
    """Raised when a clipped raster cannot be rendered as a preview."""


def build_imagery_preview(result: ImageryResult) -> ImageryPreview:
    """Reproject the same clipped image to north-up Web Mercator and encode PNG."""
    image = result.image
    try:
        indices = [image.band_order.index(band) for band in ("red", "green", "blue")]
        rgb = image.pixels[indices]
        valid = np.isfinite(rgb).all(axis=0)
        if image.nodata is not None:
            valid &= ~(rgb == image.nodata).all(axis=0)
        # NAIP supplies 8-bit display channels. Preserve their values and
        # make uncovered pixels transparent, including the reprojected corners.
        rgba = np.zeros((4, image.height_px, image.width_px), dtype=np.uint8)
        rgba[:3] = np.clip(np.where(valid[None, :, :], rgb, 0), 0, 255)
        rgba[3] = np.where(valid, 255, 0)

        source_transform = Affine(*image.transform)
        source_bounds = array_bounds(image.height_px, image.width_px, source_transform)
        bounds = transform_bounds(
            image.crs, PREVIEW_CRS, *source_bounds, densify_pts=21
        )
        _, width, height = calculate_default_transform(
            image.crs, PREVIEW_CRS, image.width_px, image.height_px, *source_bounds
        )
        scale = min(1.0, MAX_PREVIEW_SIDE_PX / max(width, height))
        width, height = max(1, round(width * scale)), max(1, round(height * scale))
        destination_transform = from_bounds(*bounds, width, height)
        destination = np.zeros((4, height, width), dtype=np.uint8)
        reproject(
            source=rgba,
            destination=destination,
            src_transform=source_transform,
            src_crs=image.crs,
            dst_transform=destination_transform,
            dst_crs=PREVIEW_CRS,
            src_alpha=4,
            dst_alpha=4,
            resampling=Resampling.nearest,
        )
        west, south, east, north = bounds
        longitudes, latitudes = transform(
            PREVIEW_CRS,
            "EPSG:4326",
            [west, east, east, west],
            [north, north, south, south],
        )
        nw, ne, se, sw = tuple(zip(longitudes, latitudes, strict=True))

        with MemoryFile() as memory:
            with memory.open(
                driver="PNG",
                width=width,
                height=height,
                count=4,
                dtype="uint8",
                transform=destination_transform,
                crs=PREVIEW_CRS,
            ) as dataset:
                dataset.write(destination)
            png = b64encode(memory.read()).decode("ascii")
    except (IndexError, ValueError, RasterioError) as error:
        raise ImageryPreviewError(
            "The clipped imagery could not be rendered."
        ) from error

    return ImageryPreview(
        item_id=result.item.item_id,
        acquired_at=result.item.acquired_at,
        png_base64=png,
        width_px=width,
        height_px=height,
        coordinates=(nw, ne, se, sw),
    )
