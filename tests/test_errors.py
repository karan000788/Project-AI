"""Tests for error codes and AppError."""

from app.errors import ERROR_MESSAGES, ERROR_STATUS, AppError, ErrorCode, is_app_error


def test_every_error_code_maps_to_a_status_and_default_message() -> None:
    for code in ErrorCode:
        error = AppError(code)
        assert error.code == code
        assert error.status == ERROR_STATUS[code]
        assert error.message == ERROR_MESSAGES[code]
        assert error.details is None
        assert is_app_error(error) is True


def test_uses_expected_statuses_for_the_main_booking_errors() -> None:
    assert AppError(ErrorCode.SLOT_UNAVAILABLE).status == 409
    assert AppError(ErrorCode.HOLD_EXPIRED).status == 410
    assert AppError(ErrorCode.RATE_LIMITED).status == 429
    assert AppError(ErrorCode.NOT_CONFIGURED).status == 503
    assert AppError(ErrorCode.INTERNAL).status == 500


def test_allows_a_safe_custom_message_details_and_status() -> None:
    error = AppError(
        ErrorCode.NOT_CONFIGURED,
        message="The service is not ready.",
        details={"checks": {"database": "unavailable"}},
        status=503,
    )

    assert error.message == "The service is not ready."
    assert error.details == {"checks": {"database": "unavailable"}}
    assert error.status == 503


def test_does_not_treat_plain_objects_as_app_errors() -> None:
    assert is_app_error({"code": "VALIDATION"}) is False
    assert is_app_error(ValueError("boom")) is False
