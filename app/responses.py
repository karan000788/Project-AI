"""Security headers and helpers that build the success and error envelopes."""

from collections.abc import Mapping
from typing import Any

from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.errors import ERROR_MESSAGES, ErrorCode, ErrorDetails
from app.schemas import ErrorEnvelope, ErrorInfo

SECURITY_HEADERS: tuple[tuple[str, str], ...] = (
    ("Strict-Transport-Security", "max-age=31536000; includeSubDomains"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("X-Frame-Options", "DENY"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
)

JSON_CONTENT_TYPE = "application/json; charset=utf-8"


def build_base_headers(request_id: str, extra: Mapping[str, str] | None = None) -> dict[str, str]:
    """Builds the headers every API response must carry."""
    headers = dict(extra or {})
    for name, value in SECURITY_HEADERS:
        headers[name] = value
    headers["X-Request-Id"] = request_id
    headers["Cache-Control"] = "no-store"
    return headers


def success_response(
    data: BaseModel | dict[str, Any] | list[Any],
    request_id: str,
    *,
    status_code: int = 200,
    meta: Mapping[str, Any] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """Wraps payload data in the standard { data, meta } envelope."""
    payload = data.model_dump(mode="json") if isinstance(data, BaseModel) else data
    meta_payload: dict[str, Any] = {"request_id": request_id}
    if meta:
        meta_payload.update({key: value for key, value in meta.items() if key != "request_id"})

    return JSONResponse(
        status_code=status_code,
        content={"data": payload, "meta": meta_payload},
        headers=build_base_headers(request_id, headers),
        media_type=JSON_CONTENT_TYPE,
    )


def error_response(
    request_id: str,
    *,
    status_code: int,
    code: ErrorCode,
    message: str | None = None,
    details: ErrorDetails = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """Builds the standard error envelope with a safe message and details."""
    envelope = ErrorEnvelope(
        error=ErrorInfo(
            code=code,
            message=message if message is not None else ERROR_MESSAGES[code],
            details=details,
            request_id=request_id,
        )
    )
    return JSONResponse(
        status_code=status_code,
        content=envelope.model_dump(mode="json"),
        headers=build_base_headers(request_id, headers),
        media_type=JSON_CONTENT_TYPE,
    )
