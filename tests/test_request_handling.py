"""Tests for request IDs, error handling and validation."""

import json
import logging
from collections.abc import Iterator

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

from app.config import Settings
from app.dependencies import get_request_id
from app.errors import AppError, ErrorCode
from app.main import register_exception_handlers
from app.middleware import RequestContextMiddleware
from app.responses import success_response
from app.schemas import ErrorEnvelope
from tests.helpers import UUID_PATTERN


class DemoPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    party_size: int = Field(ge=1, le=20)


def build_test_app() -> FastAPI:
    """App with the real middleware and handlers plus a few throwing routes."""
    app = FastAPI()
    app.state.settings = Settings(app_env="test", database_url=None)
    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    @app.get("/api/test/raw")
    async def raw() -> Response:
        return Response(content="ok", status_code=200)

    @app.get("/api/test/items/{item_id}")
    async def item(item_id: str, request: Request) -> JSONResponse:
        return success_response({"id": item_id}, get_request_id(request))

    @app.get("/api/test/boom")
    async def boom() -> Response:
        raise RuntimeError("password=hunter2 in SQL connection string")

    @app.post("/api/test/validate")
    async def validate(payload: DemoPayload) -> JSONResponse:
        return JSONResponse({"party_size": payload.party_size})

    @app.get("/api/test/policy")
    async def policy() -> Response:
        raise AppError(
            ErrorCode.POLICY_VIOLATION,
            message="Cancellation window has passed.",
            details={"hours_before_start": 12},
        )

    @app.get("/api/test/not-found")
    async def not_found() -> Response:
        raise AppError(ErrorCode.NOT_FOUND)

    return app


@pytest.fixture
def test_client() -> Iterator[TestClient]:
    with TestClient(build_test_app()) as client:
        yield client


def test_adds_a_generated_request_id_to_raw_responses(test_client: TestClient) -> None:
    response = test_client.get("/api/test/raw")
    request_id = response.headers["x-request-id"]

    assert response.status_code == 200
    assert UUID_PATTERN.fullmatch(request_id)
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_generates_a_different_request_id_for_each_call(test_client: TestClient) -> None:
    first = test_client.get("/api/test/raw")
    second = test_client.get("/api/test/raw")

    assert first.headers["x-request-id"] != second.headers["x-request-id"]


def test_turns_unknown_failures_into_a_generic_500(
    test_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger="bookanything"):
        response = test_client.get("/api/test/boom")

    body = ErrorEnvelope.model_validate(response.json())
    raw_body = response.text

    assert response.status_code == 500
    assert body.error.code == "INTERNAL"
    assert body.error.message == "An unexpected error occurred."
    assert body.error.details is None
    assert body.error.request_id == response.headers["x-request-id"]
    assert "hunter2" not in raw_body
    assert "SQL" not in raw_body

    logged = [record.getMessage() for record in caplog.records if record.name == "bookanything"]
    assert len(logged) == 1
    assert json.loads(logged[0]) == {
        "level": "error",
        "event": "request_failed",
        "request_id": body.error.request_id,
        "error_name": "RuntimeError",
    }
    assert "hunter2" not in logged[0]


def test_turns_validation_errors_into_400_with_safe_issues(test_client: TestClient) -> None:
    response = test_client.post("/api/test/validate", json={"party_size": 0})
    body = ErrorEnvelope.model_validate(response.json())
    issues = response.json()["error"]["details"]["issues"]

    assert response.status_code == 400
    assert body.error.code == "VALIDATION"
    assert body.error.message == "The request is invalid."
    assert len(issues) == 1
    assert issues[0]["path"] == ["party_size"]
    assert issues[0]["code"] == "greater_than_equal"
    assert set(issues[0]) == {"path", "code", "message"}
    assert "input" not in response.text


def test_strict_request_models_reject_unknown_fields(test_client: TestClient) -> None:
    response = test_client.post("/api/test/validate", json={"party_size": 2, "is_admin": True})
    issues = response.json()["error"]["details"]["issues"]

    assert response.status_code == 400
    assert issues[0]["path"] == ["is_admin"]
    assert issues[0]["code"] == "extra_forbidden"


def test_preserves_app_error_codes_status_and_details(test_client: TestClient) -> None:
    response = test_client.get("/api/test/policy")
    body = ErrorEnvelope.model_validate(response.json())

    assert response.status_code == 422
    assert body.error.code == "POLICY_VIOLATION"
    assert body.error.message == "Cancellation window has passed."
    assert body.error.details == {"hours_before_start": 12}


def test_does_not_log_expected_4xx_app_errors(
    test_client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger="bookanything"):
        test_client.get("/api/test/policy")
        test_client.get("/api/test/not-found")

    assert [record for record in caplog.records if record.name == "bookanything"] == []


def test_passes_path_params_to_route_handlers(test_client: TestClient) -> None:
    response = test_client.get("/api/test/items/abc")

    assert response.json()["data"] == {"id": "abc"}
