"""App configuration for recurring."""

from django.apps import AppConfig


class RecurringConfig(AppConfig):
    """Recurring transactions application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "recurring"
    verbose_name = "Recurring Transactions"
