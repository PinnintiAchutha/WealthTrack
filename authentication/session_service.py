"""Authentication security posture and lockout management service."""

from typing import Any

from django.utils import timezone

from authentication.models import LocalPasswordResetToken, User


class SessionSecurityService:
    """Provides security posture inspection and admin lockout management."""

    @staticmethod
    def get_security_posture(user: User) -> dict[str, Any]:
        """Summarize account security status for profile/admin views."""
        active_tokens = LocalPasswordResetToken.objects.filter(
            user=user, used_at__isnull=True, expires_at__gt=timezone.now()
        ).count()
        return {
            "user_id": str(user.id),
            "email": user.email,
            "role": user.role,
            "is_verified": user.is_verified,
            "is_locked": user.is_locked,
            "failed_login_attempts": user.failed_login_attempts,
            "last_login_ip": user.last_login_ip,
            "active_reset_tokens": active_tokens,
        }

    @staticmethod
    def unlock_user_account(user: User) -> User:
        """Clear failed login attempts and unlock a locked user account."""
        user.failed_login_attempts = 0
        user.locked_until = None
        user.save(update_fields=["failed_login_attempts", "locked_until", "updated_at"])
        return user
