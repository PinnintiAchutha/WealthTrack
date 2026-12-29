"""Authentication business logic and security services."""

import logging
from datetime import timedelta
from typing import Any

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core.exceptions import WealthTrackError

from .models import LocalPasswordResetToken, User, UserPreference, UserProfile

logger = logging.getLogger("wealthtrack")

MAX_FAILED_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15


class AuthService:
    """Service layer for user registration, authentication, and profile management."""

    @staticmethod
    @transaction.atomic
    def register_user(
        email: str,
        username: str,
        password: str,
        full_name: str = "",
        default_currency: str = "USD",
    ) -> User:
        """Register a new WealthTrack user with validated password and defaults."""
        if User.objects.filter(email__iexact=email).exists():
            raise WealthTrackError("An account with this email already exists.", code="email_exists")
        if User.objects.filter(username__iexact=username).exists():
            raise WealthTrackError("This username is already taken.", code="username_exists")

        validate_password(password)
        user = User.objects.create_user(email=email.lower().strip(), username=username.strip(), password=password)
        if full_name:
            user.profile.full_name = full_name.strip()
            user.profile.save(update_fields=["full_name", "updated_at"])
        if default_currency:
            user.preferences.default_currency = default_currency.upper()
            user.preferences.save(update_fields=["default_currency", "updated_at"])

        logger.info("Registered new user: %s", user.email)
        return user

    @staticmethod
    def authenticate_user(
        email: str,
        password: str,
        ip_address: str | None = None,
    ) -> User:
        """Authenticate user with brute-force lockout protection."""
        existing = User.objects.filter(email__iexact=email.strip()).first()
        if existing and existing.is_locked:
            raise WealthTrackError(
                "Account is temporarily locked due to repeated failed login attempts. Try again later.",
                code="account_locked",
            )

        user = authenticate(email=email.strip().lower(), password=password)
        if user is None:
            if existing:
                existing.failed_login_attempts += 1
                if existing.failed_login_attempts >= MAX_FAILED_LOGIN_ATTEMPTS:
                    existing.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
                    logger.warning("Locked user account due to failed logins: %s", existing.email)
                existing.save(update_fields=["failed_login_attempts", "locked_until", "updated_at"])
            raise WealthTrackError("Invalid email or password.", code="invalid_credentials")

        if not user.is_active:
            raise WealthTrackError("This account has been deactivated.", code="account_inactive")

        user.failed_login_attempts = 0
        user.locked_until = None
        if ip_address:
            user.last_login_ip = ip_address
        user.save(update_fields=["failed_login_attempts", "locked_until", "last_login_ip", "updated_at"])
        return user

    @staticmethod
    def request_local_password_reset(email: str) -> LocalPasswordResetToken | None:
        """Generate a local password reset token for development workflow."""
        user = User.objects.filter(email__iexact=email.strip(), is_active=True).first()
        if not user:
            return None
        token = LocalPasswordResetToken.issue_for_user(user)
        logger.info("Issued local password reset token for %s", user.email)
        return token

    @staticmethod
    @transaction.atomic
    def confirm_local_password_reset(token_str: str, new_password: str) -> User:
        """Validate a local reset token and update the user's password."""
        token_obj = LocalPasswordResetToken.objects.select_related("user").filter(token=token_str.strip()).first()
        if not token_obj or not token_obj.is_valid:
            raise WealthTrackError("Invalid or expired password reset token.", code="invalid_reset_token")

        validate_password(new_password, user=token_obj.user)
        user = token_obj.user
        user.set_password(new_password)
        user.failed_login_attempts = 0
        user.locked_until = None
        user.save(update_fields=["password", "failed_login_attempts", "locked_until", "updated_at"])

        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=["used_at", "updated_at"])
        logger.info("Password reset completed for %s", user.email)
        return user

    @staticmethod
    def change_password(user: User, current_password: str, new_password: str) -> None:
        """Change password after verifying the current password."""
        if not user.check_password(current_password):
            raise WealthTrackError("Current password is incorrect.", code="wrong_password")
        try:
            validate_password(new_password, user=user)
        except ValidationError as exc:
            raise WealthTrackError(" ".join(exc.messages), code="weak_password") from exc
        user.set_password(new_password)
        user.save(update_fields=["password", "updated_at"])
        logger.info("Password changed for user %s", user.email)

    @staticmethod
    def update_profile(user: User, data: dict[str, Any]) -> UserProfile:
        """Update UserProfile fields safely."""
        profile = user.profile
        allowed = {
            "full_name",
            "phone_number",
            "date_of_birth",
            "occupation",
            "monthly_income_target",
            "country",
            "city",
            "bio",
            "risk_tolerance",
        }
        for key, value in data.items():
            if key in allowed:
                setattr(profile, key, value)
        profile.full_clean()
        profile.save()
        return profile

    @staticmethod
    def update_preferences(user: User, data: dict[str, Any]) -> UserPreference:
        """Update UserPreference fields safely."""
        prefs = user.preferences
        allowed = {
            "theme",
            "default_currency",
            "date_format",
            "fiscal_month_start_day",
            "budget_alert_threshold_pct",
            "in_app_notifications",
            "compact_tables",
            "show_forecast_estimates",
        }
        for key, value in data.items():
            if key in allowed:
                setattr(prefs, key, value)
        prefs.full_clean()
        prefs.save()
        return prefs
