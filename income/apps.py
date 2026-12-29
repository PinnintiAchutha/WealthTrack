"""App configuration for income."""

from django.apps import AppConfig


class IncomeConfig(AppConfig):
    """Income application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "income"
    verbose_name = "Income Management"
