"""App configuration for transactions."""

from django.apps import AppConfig


class TransactionsConfig(AppConfig):
    """Transactions application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "transactions"
    verbose_name = "Transactions & Categories"
