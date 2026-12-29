"""Database models for SavingsGoals and SavingsContributions."""

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.models import Account
from core.models import SoftDeleteModel, UUIDTimeStampedModel
from core.utils import quantize_money
from core.validators import validate_non_negative_decimal, validate_positive_decimal


class SavingsGoal(SoftDeleteModel):
    """Represents a personal savings goal or emergency fund target."""

    class GoalType(models.TextChoices):
        EMERGENCY_FUND = "emergency_fund", "Emergency Fund"
        HOME = "home", "Home Down Payment"
        EDUCATION = "education", "Education"
        RETIREMENT = "retirement", "Retirement"
        VACATION = "vacation", "Travel / Vacation"
        VEHICLE = "vehicle", "Vehicle"
        CUSTOM = "custom", "Custom Goal"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        PAUSED = "paused", "Paused"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="savings_goals",
    )
    linked_account = models.ForeignKey(
        Account,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="savings_goals",
    )
    name = models.CharField(max_length=150)
    goal_type = models.CharField(
        max_length=20,
        choices=GoalType.choices,
        default=GoalType.CUSTOM,
        db_index=True,
    )
    target_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_decimal],
    )
    current_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    monthly_contribution_target = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[validate_non_negative_decimal],
    )
    target_date = models.DateField(null=True, blank=True)
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    priority = models.PositiveSmallIntegerField(default=2)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "wt_savings_goals"
        ordering = ["priority", "-created_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.name} ({self.current_amount}/{self.target_amount})"

    @property
    def progress_pct(self) -> Decimal:
        """Compute completion percentage capped at 100%."""
        if self.target_amount <= Decimal("0.00"):
            return Decimal("0.00")
        pct = (self.current_amount / self.target_amount) * Decimal("100.00")
        return min(quantize_money(pct), Decimal("100.00"))

    @property
    def remaining_amount(self) -> Decimal:
        """Amount still needed to reach target."""
        return max(Decimal("0.00"), quantize_money(self.target_amount - self.current_amount))


class SavingsContribution(UUIDTimeStampedModel):
    """Individual deposit toward a SavingsGoal."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="savings_contributions",
    )
    goal = models.ForeignKey(
        SavingsGoal,
        on_delete=models.CASCADE,
        related_name="contributions",
    )
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_decimal],
    )
    contribution_date = models.DateField(default=timezone.localdate, db_index=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "wt_savings_contributions"
        ordering = ["-contribution_date", "-created_at"]

    def __str__(self) -> str:
        return f"+{self.amount} to {self.goal.name} on {self.contribution_date}"
