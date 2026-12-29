"""Database models for RecurringTransactions and execution logs."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.models import Account
from core.models import SoftDeleteModel, UUIDTimeStampedModel
from core.validators import validate_positive_decimal
from transactions.models import ExpenseCategory, IncomeCategory, Transaction


class RecurringTransaction(SoftDeleteModel):
    """Scheduled recurring income, expense, or subscription."""

    class Frequency(models.TextChoices):
        WEEKLY = "weekly", "Weekly"
        BIWEEKLY = "biweekly", "Bi-Weekly"
        MONTHLY = "monthly", "Monthly"
        QUARTERLY = "quarterly", "Quarterly"
        YEARLY = "yearly", "Yearly"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recurring_transactions",
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.CASCADE,
        related_name="recurring_transactions",
    )
    title = models.CharField(max_length=200)
    transaction_type = models.CharField(
        max_length=10,
        choices=Transaction.TransactionType.choices,
        default=Transaction.TransactionType.EXPENSE,
    )
    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[validate_positive_decimal],
    )
    frequency = models.CharField(
        max_length=15,
        choices=Frequency.choices,
        default=Frequency.MONTHLY,
        db_index=True,
    )
    income_category = models.ForeignKey(
        IncomeCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    expense_category = models.ForeignKey(
        ExpenseCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    merchant_or_source = models.CharField(max_length=150, blank=True)
    start_date = models.DateField(default=timezone.localdate)
    next_run_date = models.DateField(default=timezone.localdate, db_index=True)
    last_run_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_subscription = models.BooleanField(default=False)
    auto_execute = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True, db_index=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "wt_recurring_transactions"
        ordering = ["next_run_date", "title"]
        indexes = [
            models.Index(fields=["user", "is_active", "next_run_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.get_frequency_display()} - {self.amount})"


class RecurringExecutionLog(UUIDTimeStampedModel):
    """Audit record of each recurring schedule execution."""

    recurring = models.ForeignKey(
        RecurringTransaction,
        on_delete=models.CASCADE,
        related_name="execution_logs",
    )
    generated_transaction = models.ForeignKey(
        Transaction,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    executed_for_date = models.DateField()
    status = models.CharField(max_length=20, default="success")
    message = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "wt_recurring_execution_logs"
        ordering = ["-created_at"]
