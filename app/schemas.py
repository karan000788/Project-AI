"""Pydantic request and response models shared by the API and OpenAPI docs."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.errors import ErrorCode


class StrictModel(BaseModel):
    """Base model that rejects unknown fields, matching the strict API contract."""

    model_config = ConfigDict(extra="forbid")


class Meta(StrictModel):
    """Metadata attached to every success response."""

    request_id: str = Field(min_length=1)
    page: int | None = Field(default=None, gt=0)
    page_size: int | None = Field(default=None, ge=1, le=100)
    total: int | None = Field(default=None, ge=0)
    server_time: datetime | None = None


class ErrorInfo(StrictModel):
    """Error payload. request_id always matches the X-Request-Id header."""

    code: ErrorCode
    message: str = Field(min_length=1)
    details: dict[str, Any] | list[Any] | None
    request_id: str = Field(min_length=1)


class ErrorEnvelope(StrictModel):
    """Envelope returned for every error response."""

    error: ErrorInfo


class HealthData(StrictModel):
    """Payload of GET /api/health."""

    status: Literal["ok"]
    service: str = Field(min_length=1)
    version: str = Field(min_length=1)
    environment: Literal["development", "test", "production"]
    timestamp: datetime
    uptime_seconds: int = Field(ge=0)


class HealthResponse(StrictModel):
    """Success envelope for GET /api/health."""

    data: HealthData
    meta: Meta


class ReadinessChecks(StrictModel):
    """Dependency checks reported by readiness."""

    database: Literal["ok"]


class ReadinessData(StrictModel):
    """Payload of GET /api/health/ready when the API is ready."""

    status: Literal["ready"]
    checks: ReadinessChecks
    database_latency_ms: int = Field(ge=0)
    timestamp: datetime


class ReadinessResponse(StrictModel):
    """Success envelope for GET /api/health/ready."""

    data: ReadinessData
    meta: Meta
