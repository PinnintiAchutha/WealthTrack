"""App configuration for forecasting."""

from django.apps import AppConfig


class ForecastingConfig(AppConfig):
    """Forecasting application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "forecasting"
    verbose_name = "Financial Forecasting"
