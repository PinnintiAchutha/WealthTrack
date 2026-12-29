"""User, UserProfile, UserPreference, and local password reset models."""

import secrets
import uuid
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from core.models import UUIDTimeStampedModel
from core.validators import validate_currency_code, validate_non_negative_decimal


class UserManager(BaseUserManager):
    """Custom manager for WealthTrack User model."""

    def create_user(
        self,
        email: str,
        username: str,
        password: str | None = None,
        **extra_fields,
    ) -> "User":
        """Create and save a regular WealthTrack user."""
        if not email:
            raise ValueError("Users must provide an email address.")
        if not username:
            raise ValueError("Users must provide a username.")
        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        username: str,
        password: str | None = None,
        **extra_fields,
    ) -> "User":
        """Create and save a WealthTrack superuser."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", User.Role.ADMIN)

        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser must have is_staff=True.")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser must have is_superuser=True.")
        return self.create_user(email=email, username=username, password=password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Custom enterprise User model with role-based access control."""

    class Role(models.TextChoices):
        STANDARD = "standard", "Standard User"
        ADVISOR = "advisor", "Financial Advisor"
        ADMIN = "admin", "Administrator"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, max_length=255, db_index=True)
    username = models.CharField(unique=True, max_length=150, db_index=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STANDARD,
        db_index=True,
    )
    is_active = models.BooleanField(default=True, db_index=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    date_joined = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        db_table = "wt_users"
        ordering = ["-date_joined"]
        indexes = [
            models.Index(fields=["email", "is_active"]),
            models.Index(fields=["role", "is_active"]),
        ]

    def __str__(self) -> str:
        return f"{self.username} ({self.email})"

    @property
    def is_locked(self) -> bool:
        """Check whether account is temporarily locked due to failed logins."""
        if self.locked_until and self.locked_until > timezone.now():
            return True
        return False

    @property
    def is_admin_role(self) -> bool:
        """Return True if user has admin role or superuser privileges."""
        return self.role == self.Role.ADMIN or self.is_superuser


class UserProfile(UUIDTimeStampedModel):
    """Extended personal and financial profile for a WealthTrack user."""

    class RiskTolerance(models.TextChoices):
        CONSERVATIVE = "conservative", "Conservative"
        MODERATE = "moderate", "Moderate"
        AGGRESSIVE = "aggressive", "Aggressive"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    full_name = models.CharField(max_length=200, blank=True)
    phone_number = models.CharField(max_length=30, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    occupation = models.CharField(max_length=150, blank=True)
    monthly_income_target = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    country = models.CharField(max_length=100, default="United States")
    city = models.CharField(max_length=100, blank=True)
    bio = models.TextField(blank=True)
    risk_tolerance = models.CharField(
        max_length=20,
        choices=RiskTolerance.choices,
        default=RiskTolerance.MODERATE,
    )

    class Meta:
        db_table = "wt_user_profiles"

    def __str__(self) -> str:
        return f"Profile<{self.user.username}>"

    @property
    def display_name(self) -> str:
        """Return full name if set, otherwise username."""
        return self.full_name.strip() or self.user.username

    @property
    def initials(self) -> str:
        """Compute 1-2 character avatar initials."""
        name = self.display_name
        parts = [p for p in name.split() if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        return name[:2].upper()


class UserPreference(UUIDTimeStampedModel):
    """UI, localization, and notification preferences per user."""

    class Theme(models.TextChoices):
        LIGHT = "light", "Light Mode"
        DARK = "dark", "Dark Mode"

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="preferences",
    )
    theme = models.CharField(max_length=10, choices=Theme.choices, default=Theme.LIGHT)
    default_currency = models.CharField(
        max_length=10,
        default="USD",
        validators=[validate_currency_code],
    )
    date_format = models.CharField(max_length=20, default="%Y-%m-%d")
    fiscal_month_start_day = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(28)],
    )
    budget_alert_threshold_pct = models.PositiveSmallIntegerField(
        default=80,
        validators=[MinValueValidator(10), MaxValueValidator(100)],
    )
    in_app_notifications = models.BooleanField(default=True)
    compact_tables = models.BooleanField(default=False)
    show_forecast_estimates = models.BooleanField(default=True)

    class Meta:
        db_table = "wt_user_preferences"

    def __str__(self) -> str:
        return f"Preferences<{self.user.username}: {self.theme}, {self.default_currency}>"


class LocalPasswordResetToken(UUIDTimeStampedModel):
    """Local development password reset token (no external email API required)."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="password_reset_tokens",
    )
    token = models.CharField(max_length=128, unique=True, db_index=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "wt_password_reset_tokens"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"ResetToken<{self.user.email}>"

    @classmethod
    def issue_for_user(cls, user: User, ttl_minutes: int = 30) -> "LocalPasswordResetToken":
        """Invalidate older unused tokens and issue a fresh reset token."""
        cls.objects.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
        return cls.objects.create(
            user=user,
            token=secrets.token_urlsafe(32),
            expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
        )

    @property
    def is_valid(self) -> bool:
        """Return True if token has not been used and has not expired."""
        return self.used_at is None and self.expires_at > timezone.now()
