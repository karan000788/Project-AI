"""Request middleware: request IDs, security headers and the last-resort 500."""

import json
import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.errors import ErrorCode
from app.responses import build_base_headers, error_response

logger = logging.getLogger("bookanything")


def log_server_error(request_id: str, error: BaseException) -> None:
    """Logs only safe fields. Exception messages may contain secrets or SQL."""
    logger.error(
        json.dumps(
            {
                "level": "error",
                "event": "request_failed",
                "request_id": request_id,
                "error_name": type(error).__name__,
            }
        )
    )


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Adds a server-generated request ID and baseline headers to every response.

    Unhandled exceptions become a generic 500 INTERNAL envelope here, so stack
    traces and driver messages never reach the client.
    """

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        try:
            response = await call_next(request)
        except Exception as error:  # last line of defence for unexpected failures
            log_server_error(request_id, error)
            response = error_response(
                request_id,
                status_code=500,
                code=ErrorCode.INTERNAL,
            )

        for name, value in build_base_headers(request_id).items():
            if name not in response.headers:
                response.headers[name] = value
        return response
