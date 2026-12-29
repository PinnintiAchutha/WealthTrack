"""Database model for internal WealthTrack Notifications."""

from django.conf import settings
from django.db import models
from django.utils import timezone

from core.models import UUIDTimeStampedModel


class Notification(UUIDTimeStampedModel):
    """In-app notification for budgets, payments, savings goals, and system events."""

    class Category(models.TextChoices):
        BUDGET_LIMIT = "budget_limit", "Budget Limit"
        UPCOMING_PAYMENT = "upcoming_payment", "Upcoming Payment"
        SAVINGS_GOAL = "savings_goal", "Savings Goal"
        TRANSACTION = "transaction", "Transaction"
        RECURRING_REMINDER = "recurring_reminder", "Recurring Reminder"
        SYSTEM = "system", "System"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    category = models.CharField(
        max_length=25,
        choices=Category.choices,
        default=Category.SYSTEM,
        db_index=True,
    )
    priority = models.CharField(
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    title = models.CharField(max_length=180)
    message = models.TextField()
    action_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "wt_notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.category}] {self.title}"

    def mark_read(self) -> None:
        """Mark notification as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=["is_read", "read_at", "updated_at"])
