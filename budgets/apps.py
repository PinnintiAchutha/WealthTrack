"""App configuration for budgets."""

from django.apps import AppConfig


class BudgetsConfig(AppConfig):
    """Budgets application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "budgets"
    verbose_name = "Budget Management"
