"""Database models for Budget planning and BudgetAlert tracking."""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from core.models import SoftDeleteModel, UUIDTimeStampedModel
from core.validators import validate_positive_decimal
from transactions.models import ExpenseCategory


class Budget(SoftDeleteModel):
    """Represents a monthly, weekly, or custom-period spending budget."""

    class PeriodType(models.TextChoices):
        MONTHLY = "monthly", "Monthly"
        WEEKLY = "weekly", "Weekly"
        YEARLY = "yearly", "Yearly"
        CUSTOM = "custom", "Custom Range"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="budgets",
    )
    name = models.CharField(max_length=120)
    category = models.ForeignKey(
        ExpenseCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="budgets",
        help_text="Leave blank for an overall spending budget.",
    )
    period_type = models.CharField(
        max_length=15,
        choices=PeriodType.choices,
        default=PeriodType.MONTHLY,
        db_index=True,
    )
    limit_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_decimal],
    )
    alert_threshold_pct = models.PositiveSmallIntegerField(
        default=80,
        validators=[MinValueValidator(10), MaxValueValidator(100)],
    )
    start_date = models.DateField(default=timezone.localdate)
    end_date = models.DateField(null=True, blank=True)
    rollover_enabled = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "wt_budgets"
        ordering = ["-is_active", "name"]
        indexes = [
            models.Index(fields=["user", "is_active", "period_type"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_period_type_display()}: {self.limit_amount})"


class BudgetAlert(UUIDTimeStampedModel):
    """In-app budget threshold or overspending alert."""

    class AlertLevel(models.TextChoices):
        WARNING = "warning", "Threshold Warning"
        EXCEEDED = "exceeded", "Budget Exceeded"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="budget_alerts",
    )
    budget = models.ForeignKey(
        Budget,
        on_delete=models.CASCADE,
        related_name="alerts",
    )
    level = models.CharField(max_length=15, choices=AlertLevel.choices, default=AlertLevel.WARNING)
    utilization_pct = models.DecimalField(max_digits=7, decimal_places=2, default=Decimal("0.00"))
    spent_amount = models.DecimalField(max_digits=15, decimal_places=2)
    limit_amount = models.DecimalField(max_digits=15, decimal_places=2)
    message = models.CharField(max_length=255)
    is_acknowledged = models.BooleanField(default=False)

    class Meta:
        db_table = "wt_budget_alerts"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"[{self.level.upper()}] {self.budget.name} ({self.utilization_pct}%)"
