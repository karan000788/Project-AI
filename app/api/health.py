"""System endpoints: liveness and readiness."""

import time
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.config import Settings
from app.db import check_database
from app.dependencies import get_app_settings, get_request_id
from app.errors import ErrorCode
from app.responses import error_response, success_response
from app.schemas import (
    ErrorEnvelope,
    HealthData,
    HealthResponse,
    ReadinessChecks,
    ReadinessData,
    ReadinessResponse,
)

router = APIRouter(tags=["System"])

PROCESS_STARTED_AT = time.monotonic()


@router.get(
    "/api/health",
    response_model=HealthResponse,
    operation_id="getHealth",
    summary="Liveness check",
    description="Returns 200 while the API process is running. Does not touch the database.",
    response_description="The API process is alive.",
)
async def get_health(
    request_id: Annotated[str, Depends(get_request_id)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> JSONResponse:
    data = HealthData(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        timestamp=datetime.now(UTC),
        uptime_seconds=int(time.monotonic() - PROCESS_STARTED_AT),
    )
    return success_response(data, request_id)


@router.get(
    "/api/health/ready",
    response_model=ReadinessResponse,
    operation_id="getReadiness",
    summary="Readiness check",
    description="Checks that the API can reach PostgreSQL.",
    response_description="The API is ready to serve traffic.",
    responses={
        503: {
            "model": ErrorEnvelope,
            "description": "The API is running but a dependency is not ready.",
        }
    },
)
async def get_readiness(
    request_id: Annotated[str, Depends(get_request_id)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> JSONResponse:
    database = await check_database(settings.database_url)

    if not database.ok:
        return error_response(
            request_id,
            status_code=503,
            code=ErrorCode.NOT_CONFIGURED,
            message="The service is not ready.",
            details={"checks": {"database": "unavailable"}},
        )

    data = ReadinessData(
        status="ready",
        checks=ReadinessChecks(database="ok"),
        database_latency_ms=database.latency_ms,
        timestamp=datetime.now(UTC),
    )
    return success_response(data, request_id)
