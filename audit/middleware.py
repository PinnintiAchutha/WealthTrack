"""Middleware to capture user activity history."""

import logging
import time

from django.db import DatabaseError
from django.http import HttpRequest, HttpResponse
from django.utils.deprecation import MiddlewareMixin

from .services import AuditService

logger = logging.getLogger("wealthtrack")
EXCLUDED_PREFIXES = ("/static/", "/media/", "/favicon.ico")


class AuditActivityMiddleware(MiddlewareMixin):
    """Record authenticated request paths and response latencies."""

    def process_request(self, request: HttpRequest) -> None:
        request._wt_start_time = time.monotonic()

    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        if any(request.path.startswith(p) for p in EXCLUDED_PREFIXES):
            return response

        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            start = getattr(request, "_wt_start_time", None)
            duration_ms = int((time.monotonic() - start) * 1000) if start else 0
            ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR")
            try:
                AuditService.log_activity(
                    user=user,
                    path=request.path,
                    method=request.method,
                    status_code=response.status_code,
                    duration_ms=duration_ms,
                    ip_address=ip or None,
                )
            except DatabaseError as exc:
                logger.warning("Failed to record user activity log: %s", exc)
        return response
