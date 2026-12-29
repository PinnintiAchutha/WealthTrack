"""App configuration for investments."""

from django.apps import AppConfig


class InvestmentsConfig(AppConfig):
    """Investments application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "investments"
    verbose_name = "Investment Portfolio"
