"""Stable API error codes, HTTP statuses and the AppError exception."""

from enum import StrEnum
from typing import Any

# Details are always JSON-safe and must never contain secrets or raw user input.
ErrorDetails = dict[str, Any] | list[Any] | None


class ErrorCode(StrEnum):
    """Error codes the frontend switches on. Never rename without a version bump."""

    VALIDATION = "VALIDATION"
    UNAUTHENTICATED = "UNAUTHENTICATED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    SLOT_UNAVAILABLE = "SLOT_UNAVAILABLE"
    HOLD_EXPIRED = "HOLD_EXPIRED"
    INVALID_TRANSITION = "INVALID_TRANSITION"
    POLICY_VIOLATION = "POLICY_VIOLATION"
    RATE_LIMITED = "RATE_LIMITED"
    PAYMENT_ERROR = "PAYMENT_ERROR"
    NOT_CONFIGURED = "NOT_CONFIGURED"
    # The spec's code list has no code for unexpected server failures. INTERNAL
    # is used for HTTP 500 and is recorded in docs/DECISIONS.md.
    INTERNAL = "INTERNAL"


ERROR_STATUS: dict[ErrorCode, int] = {
    ErrorCode.VALIDATION: 400,
    ErrorCode.UNAUTHENTICATED: 401,
    ErrorCode.PAYMENT_ERROR: 402,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.CONFLICT: 409,
    ErrorCode.SLOT_UNAVAILABLE: 409,
    ErrorCode.INVALID_TRANSITION: 409,
    ErrorCode.HOLD_EXPIRED: 410,
    ErrorCode.POLICY_VIOLATION: 422,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.NOT_CONFIGURED: 503,
    ErrorCode.INTERNAL: 500,
}

ERROR_MESSAGES: dict[ErrorCode, str] = {
    ErrorCode.VALIDATION: "The request is invalid.",
    ErrorCode.UNAUTHENTICATED: "Authentication is required.",
    ErrorCode.FORBIDDEN: "You do not have permission to perform this action.",
    ErrorCode.NOT_FOUND: "The requested resource was not found.",
    ErrorCode.CONFLICT: "The request conflicts with the current state of the resource.",
    ErrorCode.SLOT_UNAVAILABLE: "The selected slot is no longer available.",
    ErrorCode.HOLD_EXPIRED: "The booking hold has expired.",
    ErrorCode.INVALID_TRANSITION: "This booking status change is not allowed.",
    ErrorCode.POLICY_VIOLATION: "The request violates the business policy.",
    ErrorCode.RATE_LIMITED: "Too many requests. Please try again later.",
    ErrorCode.PAYMENT_ERROR: "The payment could not be processed.",
    ErrorCode.NOT_CONFIGURED: "This feature is not configured on the server.",
    ErrorCode.INTERNAL: "An unexpected error occurred.",
}


class AppError(Exception):
    """An expected API error with a stable code, HTTP status and safe details."""

    def __init__(
        self,
        code: ErrorCode,
        *,
        message: str | None = None,
        details: ErrorDetails = None,
        status: int | None = None,
        cause: BaseException | None = None,
    ) -> None:
        self.code = code
        self.status = status if status is not None else ERROR_STATUS[code]
        self.message = message if message is not None else ERROR_MESSAGES[code]
        self.details = details
        super().__init__(self.message)
        if cause is not None:
            self.__cause__ = cause


def is_app_error(value: object) -> bool:
    """Returns True only for AppError instances."""
    return isinstance(value, AppError)
