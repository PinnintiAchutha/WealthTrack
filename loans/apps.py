"""App configuration for loans."""

from django.apps import AppConfig


class LoansConfig(AppConfig):
    """Loans application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "loans"
    verbose_name = "Debt & Loan Management"
