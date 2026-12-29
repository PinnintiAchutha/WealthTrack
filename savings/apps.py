"""App configuration for savings."""

from django.apps import AppConfig


class SavingsConfig(AppConfig):
    """Savings application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "savings"
    verbose_name = "Savings Goals"
