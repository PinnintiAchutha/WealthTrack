"""Django admin registration for authentication models."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import LocalPasswordResetToken, User, UserPreference, UserProfile


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin configuration for custom User model."""

    list_display = ("email", "username", "role", "is_active", "is_staff", "date_joined")
    list_filter = ("role", "is_active", "is_staff")
    search_fields = ("email", "username")
    ordering = ("-date_joined",)
    fieldsets = (
        (None, {"fields": ("email", "username", "password")}),
        ("Role & Status", {"fields": ("role", "is_active", "is_staff", "is_superuser", "is_verified")}),
        ("Security", {"fields": ("failed_login_attempts", "locked_until", "last_login_ip")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """Admin configuration for UserProfile."""

    list_display = ("user", "full_name", "occupation", "country", "risk_tolerance")
    search_fields = ("user__email", "user__username", "full_name")


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    """Admin configuration for UserPreference."""

    list_display = ("user", "theme", "default_currency", "fiscal_month_start_day")


@admin.register(LocalPasswordResetToken)
class LocalPasswordResetTokenAdmin(admin.ModelAdmin):
    """Admin configuration for LocalPasswordResetToken."""

    list_display = ("user", "expires_at", "used_at", "created_at")
    readonly_fields = ("token",)
