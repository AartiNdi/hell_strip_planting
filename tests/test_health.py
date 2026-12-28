from unittest.mock import patch

from fastapi.testclient import TestClient

from hell_strip_planting import main
from hell_strip_planting.health import app


def test_get_health() -> None:
    response = TestClient(app, base_url="http://127.0.0.1").get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_local_api_rejects_untrusted_host() -> None:
    client = TestClient(app, base_url="http://127.0.0.1")
    assert client.get("/health", headers={"Host": "example.com"}).status_code == 400
    assert client.get("/health", headers={"Host": "localhost:8000"}).status_code == 200


def test_api_location_responses_are_not_cached() -> None:
    client = TestClient(app, base_url="http://127.0.0.1")
    response = client.post("/api/imagery/search", json={"bbox": [0, 0, 1, 1]})
    assert response.status_code == 422
    assert response.headers["Cache-Control"] == "no-store"


def test_local_entrypoint_disables_access_logging() -> None:
    with patch("hell_strip_planting.uvicorn.run") as run:
        main()
    run.assert_called_once_with(
        "hell_strip_planting.health:app",
        host="127.0.0.1",
        port=8000,
        access_log=False,
    )
