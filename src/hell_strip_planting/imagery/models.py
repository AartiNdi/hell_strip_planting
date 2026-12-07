"""Provider-neutral models and boundaries for bounded imagery access."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

import numpy as np

from hell_strip_planting.contracts import BoundingBox


@dataclass(frozen=True, slots=True)
class ImageryItem:
    """One catalog item with an unsigned raster asset."""

    item_id: str
    acquired_at: datetime
    bbox: tuple[float, float, float, float]
    asset_href: str


@dataclass(frozen=True, slots=True)
class ClippedImagery:
    """A bounded raster window and the metadata needed by later detection."""

    pixels: np.ndarray
    crs: str
    transform: tuple[float, float, float, float, float, float]
    band_order: tuple[str, ...]
    nodata: float | None

    @property
    def width_px(self) -> int:
        """Return the clipped raster width in pixels."""
        return int(self.pixels.shape[2])

    @property
    def height_px(self) -> int:
        """Return the clipped raster height in pixels."""
        return int(self.pixels.shape[1])


@dataclass(frozen=True, slots=True)
class ImageryResult:
    """The selected catalog item and its clipped raster window."""

    item: ImageryItem
    image: ClippedImagery


class ImageryCatalog(Protocol):
    """Replaceable catalog and signing boundary."""

    def search(
        self, bbox: BoundingBox, year: int | None = None
    ) -> Sequence[ImageryItem]:
        """Return unsigned catalog candidates intersecting the requested bounds."""

    def sign_asset(self, item: ImageryItem) -> str:
        """Return a temporary signed URL for one selected asset."""


class ImageryClipper(Protocol):
    """Replaceable bounded raster-reader boundary."""

    def clip(self, asset_href: str, bbox: BoundingBox) -> ClippedImagery:
        """Read only the raster window needed for the requested bounds."""


class ImageryError(RuntimeError):
    """Base class for expected imagery-service failures."""


class NoImageryCoverageError(ImageryError):
    """Raised when no single suitable item covers the requested bounds."""


class ImageryUpstreamError(ImageryError):
    """Raised when catalog search fails."""


class ImagerySigningError(ImageryError):
    """Raised when the selected asset cannot be signed."""


class ImageryClipError(ImageryError):
    """Raised when a bounded raster window cannot be read."""
