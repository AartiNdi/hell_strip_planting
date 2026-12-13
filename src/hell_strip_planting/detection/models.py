"""Typed boundaries and configuration for raster-only candidate detection."""

from dataclasses import dataclass
from typing import Protocol

from hell_strip_planting.contracts import AreaSearchResponse
from hell_strip_planting.imagery import ClippedImagery


@dataclass(frozen=True, slots=True)
class DetectorConfig:
    """Configurable spectral and geometry thresholds for the baseline detector."""

    ndvi_threshold: float = 0.2
    min_area_m2: float = 2.0
    max_area_m2: float = 2_500.0
    min_width_m: float = 0.5
    max_width_m: float = 15.0
    min_elongation: float = 1.5
    target_elongation: float = 6.0

    def __post_init__(self) -> None:
        """Reject threshold combinations that cannot describe a valid filter."""
        if not -1.0 < self.ndvi_threshold < 1.0:
            raise ValueError("NDVI threshold must be between -1 and 1.")
        if self.min_area_m2 <= 0 or self.max_area_m2 < self.min_area_m2:
            raise ValueError("Area thresholds must be positive and ordered.")
        if self.min_width_m <= 0 or self.max_width_m < self.min_width_m:
            raise ValueError("Width thresholds must be positive and ordered.")
        if self.min_elongation < 1.0:
            raise ValueError("Minimum elongation must be at least 1.")
        if self.target_elongation <= self.min_elongation:
            raise ValueError("Target elongation must exceed minimum elongation.")


class Detector(Protocol):
    """Replaceable boundary for candidate detection from one clipped raster."""

    def detect(self, image: ClippedImagery) -> AreaSearchResponse:
        """Return candidate polygons in EPSG:4326."""


class DetectionInputError(ValueError):
    """Raised when raster metadata cannot support the baseline detector."""
