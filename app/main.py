"""FastAPI application factory: middleware, exception handlers and routes."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import docs, health
from app.config import Settings, get_settings
from app.dependencies import get_request_id
from app.errors import ERROR_MESSAGES, AppError, ErrorCode
from app.middleware import RequestContextMiddleware, log_server_error
from app.responses import error_response

DESCRIPTION = (
    "Backend API for BookAnything. This file is generated from the same Pydantic "
    "models used at runtime. Phase 0 contains only system endpoints."
)

ALL_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]

HTTP_STATUS_TO_CODE: dict[int, ErrorCode] = {
    400: ErrorCode.VALIDATION,
    401: ErrorCode.UNAUTHENTICATED,
    403: ErrorCode.FORBIDDEN,
    404: ErrorCode.NOT_FOUND,
    405: ErrorCode.NOT_FOUND,
    409: ErrorCode.CONFLICT,
    429: ErrorCode.RATE_LIMITED,
    503: ErrorCode.NOT_CONFIGURED,
}


def register_exception_handlers(app: FastAPI) -> None:
    """Registers JSON envelope handlers for expected and unexpected errors."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        request_id = get_request_id(request)
        if exc.status >= 500:
            log_server_error(request_id, exc)
        return error_response(
            request_id,
            status_code=exc.status,
            code=exc.code,
            message=exc.message,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        request_id = get_request_id(request)
        issues: list[dict[str, object]] = []
        for error in exc.errors():
            location = list(error.get("loc", ()))
            if location and location[0] in {"body", "query", "path", "header", "cookie"}:
                location = location[1:]
            issues.append(
                {
                    "path": location,
                    "code": str(error.get("type", "value_error")),
                    "message": str(error.get("msg", "Invalid value.")),
                }
            )
        return error_response(
            request_id,
            status_code=400,
            code=ErrorCode.VALIDATION,
            message=ERROR_MESSAGES[ErrorCode.VALIDATION],
            details={"issues": issues},
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        request_id = get_request_id(request)
        if exc.status_code in (404, 405):
            return error_response(
                request_id,
                status_code=404,
                code=ErrorCode.NOT_FOUND,
                message="The requested endpoint was not found.",
            )
        code = HTTP_STATUS_TO_CODE.get(
            exc.status_code,
            ErrorCode.INTERNAL if exc.status_code >= 500 else ErrorCode.VALIDATION,
        )
        return error_response(request_id, status_code=exc.status_code, code=code)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Builds the API application. Tests pass explicit settings."""
    app_settings = settings or get_settings()

    app = FastAPI(
        title="BookAnything API",
        version=app_settings.app_version,
        description=DESCRIPTION,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        openapi_tags=[
            {
                "name": "System",
                "description": "Health and readiness endpoints.",
            }
        ],
        servers=[{"url": "/", "description": "Current deployment"}],
    )
    app.state.settings = app_settings

    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(docs.router)

    @app.api_route("/{path:path}", methods=ALL_METHODS, include_in_schema=False)
    async def not_found(request: Request) -> JSONResponse:
        return error_response(
            get_request_id(request),
            status_code=404,
            code=ErrorCode.NOT_FOUND,
            message="The requested endpoint was not found.",
        )

    return app


app = create_app()
