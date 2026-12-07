"""Bounded, replaceable imagery access for checkpoint 2a."""

from hell_strip_planting.imagery.models import (
    ClippedImagery,
    ImageryCatalog,
    ImageryClipError,
    ImageryClipper,
    ImageryItem,
    ImageryResult,
    ImagerySigningError,
    ImageryUpstreamError,
    NoImageryCoverageError,
)
from hell_strip_planting.imagery.naip import (
    PlanetaryComputerNaipCatalog,
    RasterioClipper,
)
from hell_strip_planting.imagery.service import ImageryService

__all__ = [
    "ClippedImagery",
    "ImageryCatalog",
    "ImageryClipError",
    "ImageryClipper",
    "ImageryItem",
    "ImageryResult",
    "ImageryService",
    "ImagerySigningError",
    "ImageryUpstreamError",
    "NoImageryCoverageError",
    "PlanetaryComputerNaipCatalog",
    "RasterioClipper",
]
