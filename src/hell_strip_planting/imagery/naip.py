"""Microsoft Planetary Computer NAIP catalog and raster adapters."""

from collections.abc import Callable, Sequence
from datetime import datetime
from math import ceil, floor
from typing import Any, ClassVar

import planetary_computer
import rasterio
from pystac_client import Client
from rasterio.errors import RasterioError, WindowError
from rasterio.warp import transform_bounds
from rasterio.windows import Window, from_bounds

from hell_strip_planting.contracts import BoundingBox
from hell_strip_planting.imagery.models import (
    ClippedImagery,
    ImageryClipError,
    ImageryItem,
    ImagerySigningError,
    ImageryUpstreamError,
)

PLANETARY_COMPUTER_STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
NAIP_COLLECTION = "naip"
NAIP_ASSET_KEY = "image"
NAIP_BAND_ORDER = ("red", "green", "blue", "nir")


class PlanetaryComputerNaipCatalog:
    """Thin adapter around the Planetary Computer STAC catalog."""

    stac_url: ClassVar[str] = PLANETARY_COMPUTER_STAC_URL

    def __init__(
        self,
        client: Any | None = None,
        signer: Callable[[str], str] = planetary_computer.sign,
    ) -> None:
        self._client = client
        self._signer = signer

    def search(
        self, bbox: BoundingBox, year: int | None = None
    ) -> Sequence[ImageryItem]:
        """Search NAIP by EPSG:4326 bounds and an optional acquisition year."""
        parameters: dict[str, Any] = {
            "collections": [NAIP_COLLECTION],
            "bbox": list(bbox.root),
        }
        if year is not None:
            parameters["datetime"] = f"{year}-01-01/{year}-12-31"

        try:
            client = self._client or Client.open(self.stac_url)
            items = client.search(**parameters).items()
            return tuple(
                candidate
                for item in items
                if (candidate := _to_imagery_item(item)) is not None
            )
        except Exception as error:
            raise ImageryUpstreamError("The imagery catalog search failed.") from error

    def sign_asset(self, item: ImageryItem) -> str:
        """Sign one selected asset without retaining or returning credentials."""
        try:
            return self._signer(item.asset_href)
        except Exception as error:
            raise ImagerySigningError(
                "The imagery asset could not be signed."
            ) from error


class RasterioClipper:
    """Read a bounded raster window and preserve its native projected CRS."""

    def clip(self, asset_href: str, bbox: BoundingBox) -> ClippedImagery:
        """Transform EPSG:4326 bounds and read only their intersecting window."""
        try:
            with rasterio.open(asset_href) as dataset:
                if dataset.crs is None:
                    raise ImageryClipError(
                        "The imagery asset has no coordinate system."
                    )

                projected_bounds = transform_bounds(
                    "EPSG:4326",
                    dataset.crs,
                    bbox.west,
                    bbox.south,
                    bbox.east,
                    bbox.north,
                    densify_pts=21,
                )
                fractional_window = from_bounds(
                    *projected_bounds, transform=dataset.transform
                )
                window = _pixel_window(fractional_window).intersection(
                    Window(0, 0, dataset.width, dataset.height)
                )
                pixels = dataset.read(window=window)
                if pixels.size == 0:
                    raise ImageryClipError("The requested raster window is empty.")

                transform = dataset.window_transform(window)
                return ClippedImagery(
                    pixels=pixels,
                    crs=dataset.crs.to_string(),
                    transform=tuple(transform)[:6],
                    band_order=_band_order(dataset.count),
                    nodata=dataset.nodata,
                )
        except ImageryClipError:
            raise
        except (RasterioError, WindowError, ValueError) as error:
            raise ImageryClipError("The imagery asset could not be clipped.") from error


def _to_imagery_item(item: Any) -> ImageryItem | None:
    """Convert one STAC item when it has the fields needed for NAIP clipping."""
    asset = item.assets.get(NAIP_ASSET_KEY)
    acquired_at: datetime | None = item.datetime
    if asset is None or acquired_at is None or item.bbox is None:
        return None
    west, south, east, north = item.bbox
    return ImageryItem(
        item_id=item.id,
        acquired_at=acquired_at,
        bbox=(float(west), float(south), float(east), float(north)),
        asset_href=asset.href,
    )


def _pixel_window(window: Window) -> Window:
    """Expand a fractional window to whole pixels so the AOI remains covered."""
    column_offset = floor(window.col_off)
    row_offset = floor(window.row_off)
    column_stop = ceil(window.col_off + window.width)
    row_stop = ceil(window.row_off + window.height)
    return Window(
        column_offset,
        row_offset,
        column_stop - column_offset,
        row_stop - row_offset,
    )


def _band_order(count: int) -> tuple[str, ...]:
    """Describe NAIP's RGB/NIR ordering and retain names for unexpected extras."""
    known = list(NAIP_BAND_ORDER[:count])
    known.extend(f"band_{index}" for index in range(len(known) + 1, count + 1))
    return tuple(known)
