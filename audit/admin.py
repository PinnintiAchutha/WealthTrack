"""Django admin registration for audit models."""

from django.contrib import admin

from .models import AuditLog, UserActivityLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Admin configuration for AuditLog."""

    list_display = ("action", "severity", "entity_type", "user", "created_at")
    list_filter = ("action", "severity", "entity_type")
    search_fields = ("description", "entity_id", "user__email")
    readonly_fields = ("created_at",)


@admin.register(UserActivityLog)
class UserActivityLogAdmin(admin.ModelAdmin):
    """Admin configuration for UserActivityLog."""

    list_display = ("user", "method", "path", "status_code", "duration_ms", "created_at")
    list_filter = ("method", "status_code")
