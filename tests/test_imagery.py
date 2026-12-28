import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pystac import Item
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds
from rasterio.warp import transform_bounds

from hell_strip_planting.contracts import (
    AREA_SEARCH_REQUEST_EXAMPLE,
    BoundingBox,
    SearchAreaTooLargeError,
)
from hell_strip_planting.health import app, get_imagery_service
from hell_strip_planting.imagery import (
    ClippedImagery,
    ImageryItem,
    ImageryService,
    ImagerySigningError,
    ImageryUpstreamError,
    NoImageryCoverageError,
    PlanetaryComputerNaipCatalog,
    RasterioClipper,
)

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "naip_search.json"
BOUNDS = BoundingBox.model_validate(AREA_SEARCH_REQUEST_EXAMPLE["bbox"])


class FakeCatalog:
    def __init__(
        self,
        items: Sequence[ImageryItem] = (),
        signing_error: ImagerySigningError | None = None,
        search_error: ImageryUpstreamError | None = None,
    ) -> None:
        self.items = items
        self.signing_error = signing_error
        self.search_error = search_error
        self.search_calls: list[tuple[BoundingBox, int | None]] = []
        self.signed_items: list[ImageryItem] = []

    def search(
        self, bbox: BoundingBox, year: int | None = None
    ) -> Sequence[ImageryItem]:
        self.search_calls.append((bbox, year))
        if self.search_error is not None:
            raise self.search_error
        return self.items

    def sign_asset(self, item: ImageryItem) -> str:
        self.signed_items.append(item)
        if self.signing_error is not None:
            raise self.signing_error
        return f"memory://signed/{item.item_id}"


class FakeClipper:
    def __init__(self) -> None:
        self.asset_hrefs: list[str] = []

    def clip(self, asset_href: str, _bbox: BoundingBox) -> ClippedImagery:
        self.asset_hrefs.append(asset_href)
        return ClippedImagery(
            pixels=np.zeros((4, 3, 5), dtype=np.uint8),
            crs="EPSG:26915",
            transform=(1.0, 0.0, 0.0, 0.0, -1.0, 0.0),
            band_order=("red", "green", "blue", "nir"),
            nodata=None,
        )


class RecordedSearch:
    def __init__(self, items: Sequence[Item]) -> None:
        self._items = items

    def items(self) -> Sequence[Item]:
        return self._items


class RecordedClient:
    def __init__(self, items: Sequence[Item]) -> None:
        self._items = items
        self.parameters: dict[str, Any] = {}

    def search(self, **parameters: Any) -> RecordedSearch:
        self.parameters = parameters
        return RecordedSearch(self._items)


def imagery_item(
    item_id: str, year: int, bbox: tuple[float, float, float, float]
) -> ImageryItem:
    return ImageryItem(
        item_id=item_id,
        acquired_at=datetime(year, 8, 20, tzinfo=UTC),
        bbox=bbox,
        asset_href=f"https://example.invalid/{item_id}.tif",
    )


def load_recorded_items() -> list[Item]:
    payload = json.loads(FIXTURE_PATH.read_text())
    return [Item.from_dict(feature) for feature in payload["features"]]


def test_naip_catalog_uses_collection_bbox_and_optional_year() -> None:
    client = RecordedClient(load_recorded_items())
    catalog = PlanetaryComputerNaipCatalog(client, signer=lambda href: href)

    items = catalog.search(BOUNDS, year=2024)

    assert client.parameters == {
        "collections": ["naip"],
        "bbox": list(BOUNDS.root),
        "datetime": "2024-01-01/2024-12-31",
    }
    assert [item.item_id for item in items] == [
        "naip-2022",
        "naip-2024",
        "naip-partial-2025",
    ]


def test_service_selects_newest_item_that_fully_covers_bounds() -> None:
    catalog = FakeCatalog(
        items=[
            imagery_item("older", 2022, (-95.42, 30.20, -95.40, 30.23)),
            imagery_item("newer", 2024, (-95.42, 30.20, -95.40, 30.23)),
            imagery_item("partial", 2025, (-95.411, 30.216, -95.409, 30.219)),
        ]
    )
    clipper = FakeClipper()

    result = ImageryService(catalog, clipper).fetch(BOUNDS)

    assert result.item.item_id == "newer"
    assert [item.item_id for item in catalog.signed_items] == ["newer"]
    assert clipper.asset_hrefs == ["memory://signed/newer"]


def test_service_honors_requested_year() -> None:
    catalog = FakeCatalog(
        items=[
            imagery_item("2022", 2022, (-95.42, 30.20, -95.40, 30.23)),
            imagery_item("2024", 2024, (-95.42, 30.20, -95.40, 30.23)),
        ]
    )

    result = ImageryService(catalog, FakeClipper()).fetch(BOUNDS, year=2022)

    assert result.item.item_id == "2022"
    assert catalog.search_calls == [(BOUNDS, 2022)]


def test_service_reports_no_full_coverage() -> None:
    catalog = FakeCatalog(
        items=[imagery_item("partial", 2025, (-95.411, 30.216, -95.409, 30.219))]
    )

    with pytest.raises(NoImageryCoverageError):
        ImageryService(catalog, FakeClipper()).fetch(BOUNDS)

    assert catalog.signed_items == []


def test_invalid_bounds_are_rejected_before_service_use() -> None:
    with pytest.raises(ValidationError):
        BoundingBox.model_validate([-95.40, 30.21, -95.41, 30.22])


def test_oversize_bounds_are_rejected_before_catalog_search() -> None:
    catalog = FakeCatalog()
    oversize = BoundingBox.model_validate([-95.42, 30.21, -95.40, 30.22])

    with pytest.raises(SearchAreaTooLargeError):
        ImageryService(catalog, FakeClipper()).fetch(oversize)

    assert catalog.search_calls == []


def test_signing_failure_stops_before_raster_read() -> None:
    item = imagery_item("selected", 2024, (-95.42, 30.20, -95.40, 30.23))
    catalog = FakeCatalog(
        items=[item],
        signing_error=ImagerySigningError("The imagery asset could not be signed."),
    )
    clipper = FakeClipper()

    with pytest.raises(ImagerySigningError):
        ImageryService(catalog, clipper).fetch(BOUNDS)

    assert clipper.asset_hrefs == []


def test_naip_catalog_normalizes_signer_failure() -> None:
    def fail_signing(_href: str) -> str:
        raise RuntimeError("provider response containing credentials")

    item = imagery_item("selected", 2024, (-95.42, 30.20, -95.40, 30.23))
    catalog = PlanetaryComputerNaipCatalog(RecordedClient([]), signer=fail_signing)

    with pytest.raises(ImagerySigningError) as captured:
        catalog.sign_asset(item)

    assert "credentials" not in str(captured.value)


def test_rasterio_clipper_transforms_bounds_and_reads_only_requested_window() -> None:
    pixels = np.arange(4 * 20 * 20, dtype=np.uint16).reshape(4, 20, 20)
    projected_bounds = transform_bounds(
        "EPSG:4326", "EPSG:3857", -95.42, 30.20, -95.40, 30.23
    )
    transform = from_bounds(*projected_bounds, 20, 20)

    with MemoryFile() as memory_file:
        with memory_file.open(
            driver="GTiff",
            width=20,
            height=20,
            count=4,
            dtype=pixels.dtype,
            crs="EPSG:3857",
            transform=transform,
        ) as dataset:
            dataset.write(pixels)

        clipped = RasterioClipper().clip(memory_file.name, BOUNDS)

    assert clipped.pixels.shape[0] == 4
    assert 0 < clipped.width_px < 20
    assert 0 < clipped.height_px < 20
    assert clipped.crs == "EPSG:3857"
    assert clipped.band_order == ("red", "green", "blue", "nir")


def test_imagery_endpoint_returns_safe_metadata_without_signed_url() -> None:
    catalog = FakeCatalog(
        items=[imagery_item("selected", 2024, (-95.42, 30.20, -95.40, 30.23))]
    )
    app.dependency_overrides[get_imagery_service] = lambda: ImageryService(
        catalog, FakeClipper()
    )
    try:
        response = TestClient(app, base_url="http://127.0.0.1").post(
            "/api/imagery/search", json=AREA_SEARCH_REQUEST_EXAMPLE
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    body = response.json()
    assert body["item_id"] == "selected"
    assert body["source_crs"] == "EPSG:26915"
    assert body["band_order"] == ["red", "green", "blue", "nir"]
    assert "href" not in json.dumps(body).lower()
    assert "token" not in json.dumps(body).lower()


def test_imagery_endpoint_maps_no_coverage_to_shared_error() -> None:
    app.dependency_overrides[get_imagery_service] = lambda: ImageryService(
        FakeCatalog(), FakeClipper()
    )
    try:
        response = TestClient(app, base_url="http://127.0.0.1").post(
            "/api/imagery/search", json=AREA_SEARCH_REQUEST_EXAMPLE
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "no_coverage"


def test_imagery_endpoint_maps_signing_failure_without_leaking_details() -> None:
    item = imagery_item("selected", 2024, (-95.42, 30.20, -95.40, 30.23))
    service = ImageryService(
        FakeCatalog(
            items=[item],
            signing_error=ImagerySigningError("secret signing response"),
        ),
        FakeClipper(),
    )
    app.dependency_overrides[get_imagery_service] = lambda: service
    try:
        response = TestClient(app, base_url="http://127.0.0.1").post(
            "/api/imagery/search", json=AREA_SEARCH_REQUEST_EXAMPLE
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "code": "upstream_failure",
            "message": "An upstream service could not complete the request.",
            "details": {"stage": "signing"},
        }
    }


def test_imagery_endpoint_maps_catalog_failure_to_shared_error() -> None:
    service = ImageryService(
        FakeCatalog(search_error=ImageryUpstreamError("private provider response")),
        FakeClipper(),
    )
    app.dependency_overrides[get_imagery_service] = lambda: service
    try:
        response = TestClient(app, base_url="http://127.0.0.1").post(
            "/api/imagery/search", json=AREA_SEARCH_REQUEST_EXAMPLE
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "code": "upstream_failure",
            "message": "An upstream service could not complete the request.",
            "details": {"stage": "catalog"},
        }
    }


def test_imagery_endpoint_rejects_oversize_bounds_before_catalog_access(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_if_opened(*_args: object, **_kwargs: object) -> None:
        pytest.fail("catalog must not open for oversize bounds")

    monkeypatch.setattr("hell_strip_planting.imagery.naip.Client.open", fail_if_opened)

    response = TestClient(app, base_url="http://127.0.0.1").post(
        "/api/imagery/search",
        json={"bbox": [-95.42, 30.21, -95.40, 30.22]},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "search_area_too_large"


def test_imagery_endpoint_rejects_invalid_bounds() -> None:
    response = TestClient(app, base_url="http://127.0.0.1").post(
        "/api/imagery/search",
        json={"bbox": [-95.40, 30.21, -95.41, 30.22]},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


def test_recorded_fixture_contains_no_signed_urls() -> None:
    fixture_text = FIXTURE_PATH.read_text()

    assert "sig=" not in fixture_text
    assert "token=" not in fixture_text
