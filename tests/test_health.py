from fastapi.testclient import TestClient

from hell_strip_planting.health import app


def test_get_health() -> None:
    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
