"""Tests for the success and error envelopes."""

import json

import pytest
from pydantic import ValidationError

from app.errors import ErrorCode
from app.responses import error_response, success_response
from app.schemas import ErrorEnvelope, Meta, StrictModel

REQUEST_ID = "11111111-1111-4111-8111-111111111111"


class ExampleData(StrictModel):
    id: str


class ExampleEnvelope(StrictModel):
    data: ExampleData
    meta: Meta


def test_success_envelope_wraps_data_and_sets_headers() -> None:
    response = success_response({"answer": 42}, REQUEST_ID)
    body = json.loads(bytes(response.body).decode("utf-8"))

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json; charset=utf-8"
    assert response.headers["x-request-id"] == REQUEST_ID
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert body == {"data": {"answer": 42}, "meta": {"request_id": REQUEST_ID}}
    assert Meta.model_validate(body["meta"]).request_id == REQUEST_ID


def test_keeps_pagination_and_server_time_in_meta_when_supplied() -> None:
    now = "2026-01-02T03:04:05.000Z"
    response = success_response(
        [],
        REQUEST_ID,
        meta={"page": 2, "page_size": 25, "total": 51, "server_time": now},
    )
    body = json.loads(bytes(response.body).decode("utf-8"))

    assert body["meta"] == {
        "request_id": REQUEST_ID,
        "page": 2,
        "page_size": 25,
        "total": 51,
        "server_time": now,
    }


def test_strict_envelope_model_rejects_extra_fields() -> None:
    valid = ExampleEnvelope.model_validate(
        {"data": {"id": "abc"}, "meta": {"request_id": REQUEST_ID}}
    )
    assert valid.data.id == "abc"

    with pytest.raises(ValidationError):
        ExampleEnvelope.model_validate(
            {
                "data": {"id": "abc", "extra": True},
                "meta": {"request_id": REQUEST_ID},
            }
        )


def test_error_envelope_uses_null_details_by_default() -> None:
    response = error_response(
        REQUEST_ID,
        status_code=403,
        code=ErrorCode.FORBIDDEN,
        message="Not allowed.",
    )
    body = ErrorEnvelope.model_validate(json.loads(bytes(response.body).decode("utf-8")))

    assert response.status_code == 403
    assert body.model_dump(mode="json") == {
        "error": {
            "code": "FORBIDDEN",
            "message": "Not allowed.",
            "details": None,
            "request_id": REQUEST_ID,
        }
    }
    assert list(json.loads(bytes(response.body).decode("utf-8")).keys()) == ["error"]


def test_keeps_error_details_and_custom_headers() -> None:
    response = error_response(
        REQUEST_ID,
        status_code=429,
        code=ErrorCode.RATE_LIMITED,
        message="Slow down.",
        details={"retry_after_seconds": 30},
        headers={"Retry-After": "30"},
    )
    body = ErrorEnvelope.model_validate(json.loads(bytes(response.body).decode("utf-8")))

    assert response.headers["retry-after"] == "30"
    assert body.error.details == {"retry_after_seconds": 30}
