"""Custom exceptions and DRF exception handler for WealthTrack."""

import logging
from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("wealthtrack")


class WealthTrackError(Exception):
    """Base domain exception for WealthTrack."""

    default_message = "An unexpected financial processing error occurred."
    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, message: str | None = None, code: str = "wealthtrack_error") -> None:
        self.message = message or self.default_message
        self.code = code
        super().__init__(self.message)


class InsufficientFundsError(WealthTrackError):
    """Raised when an account lacks sufficient balance for an operation."""

    default_message = "Insufficient funds in the selected account."


class BudgetExceededError(WealthTrackError):
    """Raised when a strict budget limit is exceeded."""

    default_message = "This transaction exceeds the configured budget limit."


class ImportValidationError(WealthTrackError):
    """Raised when CSV/JSON import data fails validation."""

    default_message = "Imported data failed validation."


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Normalize DRF and domain exceptions into consistent JSON responses."""
    if isinstance(exc, WealthTrackError):
        logger.warning("Domain error [%s]: %s", exc.code, exc.message)
        return Response(
            {"error": {"code": exc.code, "message": exc.message}},
            status=exc.status_code,
        )

    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            "error": {
                "code": getattr(exc, "default_code", "api_error"),
                "details": response.data,
            }
        }
    return response
