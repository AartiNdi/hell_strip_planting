"""Bounded imagery selection and clipping orchestration."""

from hell_strip_planting.contracts import BoundingBox, enforce_search_area_cap
from hell_strip_planting.imagery.models import (
    ImageryCatalog,
    ImageryClipper,
    ImageryResult,
    NoImageryCoverageError,
)


class ImageryService:
    """Select and clip imagery without exposing provider credentials."""

    def __init__(self, catalog: ImageryCatalog, clipper: ImageryClipper) -> None:
        self._catalog = catalog
        self._clipper = clipper

    def fetch(self, bbox: BoundingBox, year: int | None = None) -> ImageryResult:
        """Return the newest suitable clipped image for capped EPSG:4326 bounds."""
        enforce_search_area_cap(bbox)
        candidates = self._catalog.search(bbox, year)
        suitable = [
            item
            for item in candidates
            if _covers(item.bbox, bbox)
            and (year is None or item.acquired_at.year == year)
        ]
        if not suitable:
            raise NoImageryCoverageError(
                "No suitable imagery covers the requested area."
            )

        item = max(suitable, key=lambda candidate: candidate.acquired_at)
        signed_href = self._catalog.sign_asset(item)
        image = self._clipper.clip(signed_href, bbox)
        return ImageryResult(item=item, image=image)


def _covers(
    item_bbox: tuple[float, float, float, float], requested_bbox: BoundingBox
) -> bool:
    """Return whether one item fully covers the requested EPSG:4326 bounds."""
    west, south, east, north = item_bbox
    return (
        west <= requested_bbox.west
        and south <= requested_bbox.south
        and east >= requested_bbox.east
        and north >= requested_bbox.north
    )
