"""App configuration for audit."""

from django.apps import AppConfig


class AuditConfig(AppConfig):
    """Audit application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "audit"
    verbose_name = "Audit Trail & Activity"
