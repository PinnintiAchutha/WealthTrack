"""App configuration for reports."""

from django.apps import AppConfig


class ReportsConfig(AppConfig):
    """Reports application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "reports"
    verbose_name = "Reports & Import/Export"
