"""Tests for the API documentation routes and the JSON 404 fallback."""

import pytest
from fastapi.testclient import TestClient

from app.schemas import ErrorEnvelope


def test_serves_the_documentation_html_shell(client: TestClient) -> None:
    response = client.get("/api/docs")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    assert response.headers["x-request-id"]
    assert "BookAnything API Reference" in response.text
    assert "/api/docs/openapi" in response.text


def test_serves_the_generated_yaml(client: TestClient) -> None:
    response = client.get("/api/docs/openapi")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/yaml; charset=utf-8"
    assert "openapi: 3.1.0" in response.text
    assert "/api/health" in response.text


@pytest.mark.parametrize("method", ["GET", "POST", "DELETE", "PATCH"])
def test_unknown_api_routes_return_a_json_404_envelope(client: TestClient, method: str) -> None:
    response = client.request(method, "/api/v1/unknown")
    body = ErrorEnvelope.model_validate(response.json())

    assert response.status_code == 404
    assert body.error.code == "NOT_FOUND"
    assert body.error.request_id == response.headers["x-request-id"]


def test_unknown_non_api_paths_also_return_the_json_404_envelope(client: TestClient) -> None:
    response = client.get("/definitely-not-a-route")
    body = ErrorEnvelope.model_validate(response.json())

    assert response.status_code == 404
    assert body.error.code == "NOT_FOUND"
