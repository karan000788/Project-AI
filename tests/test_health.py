"""Tests for GET /api/health."""

from datetime import datetime

from fastapi.testclient import TestClient

from app.schemas import HealthResponse


def test_returns_a_valid_success_envelope(client: TestClient) -> None:
    response = client.get("/api/health")
    body = HealthResponse.model_validate(response.json())

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json; charset=utf-8"
    assert response.headers["x-request-id"] == body.meta.request_id
    assert response.headers["cache-control"] == "no-store"
    assert "max-age=" in response.headers["strict-transport-security"]
    assert body.data.status == "ok"
    assert body.data.service == "bookanything-backend"
    assert body.data.version == "0.1.0"
    assert body.data.environment == "test"
    assert body.data.uptime_seconds >= 0
    assert isinstance(datetime.fromisoformat(body.data.timestamp.isoformat()), datetime)


def test_does_not_cache_the_health_response(client: TestClient) -> None:
    response = client.get("/api/health")

    assert "pragma" not in response.headers
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
