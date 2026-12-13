"""Raster-only candidate detection for checkpoint 3a."""

from hell_strip_planting.detection.models import (
    DetectionInputError,
    Detector,
    DetectorConfig,
)
from hell_strip_planting.detection.raster import (
    RasterHeuristicDetector,
    detect_candidates,
)

__all__ = [
    "DetectionInputError",
    "Detector",
    "DetectorConfig",
    "RasterHeuristicDetector",
    "detect_candidates",
]
