"""Service layer for recording and querying audit logs."""

import logging
from typing import Any

from .models import AuditLog, UserActivityLog

logger = logging.getLogger("wealthtrack")


class AuditService:
    """Provides structured audit logging across WealthTrack modules."""

    @staticmethod
    def log_action(
        user,
        action: str,
        entity_type: str,
        description: str,
        entity_id: str = "",
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        severity: str = AuditLog.Severity.INFO,
        ip_address: str | None = None,
        user_agent: str = "",
    ) -> AuditLog:
        """Create an AuditLog entry."""
        entry = AuditLog.objects.create(
            user=user if getattr(user, "is_authenticated", False) else None,
            action=action,
            severity=severity,
            entity_type=entity_type,
            entity_id=str(entity_id),
            description=description,
            old_values=old_values or {},
            new_values=new_values or {},
            ip_address=ip_address,
            user_agent=user_agent[:255],
        )
        return entry

    @staticmethod
    def log_activity(
        user,
        path: str,
        method: str,
        status_code: int,
        duration_ms: int,
        ip_address: str | None = None,
    ) -> UserActivityLog | None:
        """Record an authenticated HTTP activity entry."""
        if not user or not getattr(user, "is_authenticated", False):
            return None
        return UserActivityLog.objects.create(
            user=user,
            path=path[:255],
            method=method[:10],
            status_code=status_code,
            duration_ms=max(0, duration_ms),
            ip_address=ip_address,
        )
