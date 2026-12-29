"""Tests for GET /api/health/ready."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.schemas import ErrorEnvelope, ReadinessResponse
from tests.helpers import TEST_DATABASE_URL


def make_client(database_url: str | None) -> TestClient:
    app = create_app(Settings(app_env="test", database_url=database_url))
    return TestClient(app)


def test_returns_503_with_a_generic_error_when_database_is_not_configured() -> None:
    with make_client(None) as client:
        response = client.get("/api/health/ready")
    body = ErrorEnvelope.model_validate(response.json())

    assert response.status_code == 503
    assert body.error.code == "NOT_CONFIGURED"
    assert body.error.message == "The service is not ready."
    assert body.error.details == {"checks": {"database": "unavailable"}}
    assert response.headers["x-request-id"] == body.error.request_id


def test_returns_200_when_postgresql_answers() -> None:
    with make_client(TEST_DATABASE_URL) as client:
        response = client.get("/api/health/ready")
    body = ReadinessResponse.model_validate(response.json())

    assert response.status_code == 200
    assert body.data.status == "ready"
    assert body.data.checks.database == "ok"
    assert body.data.database_latency_ms >= 0


def test_returns_a_safe_503_when_the_database_url_is_unreachable() -> None:
    unreachable_url = "postgresql://postgres:super-secret-password@127.0.0.1:1/bookanything_test"
    with make_client(unreachable_url) as client:
        response = client.get("/api/health/ready")

    assert response.status_code == 503
    assert "super-secret-password" not in response.text
    assert ErrorEnvelope.model_validate(response.json()).error.code == "NOT_CONFIGURED"
