"""Internal notification generation and management service."""

from datetime import timedelta

from django.utils import timezone

from budgets.services import BudgetService
from loans.models import Loan
from recurring.services import RecurringService
from savings.models import SavingsGoal

from .models import Notification


class NotificationService:
    """Generates and manages in-app financial notifications."""

    @staticmethod
    def create_notification(
        user,
        title: str,
        message: str,
        category: str = Notification.Category.SYSTEM,
        priority: str = Notification.Priority.MEDIUM,
        action_url: str = "",
    ) -> Notification:
        """Create an internal notification."""
        return Notification.objects.create(
            user=user,
            title=title[:180],
            message=message,
            category=category,
            priority=priority,
            action_url=action_url,
        )

    @staticmethod
    def sync_user_notifications(user) -> int:
        """Evaluate budgets, upcoming recurring items, loan due dates, and savings goals."""
        if not getattr(user.preferences, "in_app_notifications", True):
            return 0

        created = 0
        # 1. Budget alerts
        for alert in BudgetService.evaluate_budget_alerts(user):
            NotificationService.create_notification(
                user=user,
                title=f"Budget Alert: {alert.budget.name}",
                message=alert.message,
                category=Notification.Category.BUDGET_LIMIT,
                priority=Notification.Priority.HIGH if alert.level == "exceeded" else Notification.Priority.MEDIUM,
                action_url="/budgets/",
            )
            created += 1

        # 2. Upcoming recurring transactions within 5 days
        for item in RecurringService.get_upcoming_payments(user, days_ahead=5):
            title = f"Upcoming {item.get_transaction_type_display()}: {item.title}"
            if not Notification.objects.filter(user=user, title=title, is_read=False).exists():
                NotificationService.create_notification(
                    user=user,
                    title=title,
                    message=f"Scheduled for {item.next_run_date.isoformat()} — Amount: {item.amount}.",
                    category=Notification.Category.RECURRING_REMINDER,
                    priority=Notification.Priority.MEDIUM,
                    action_url="/recurring/",
                )
                created += 1

        # 3. Upcoming loan payments within 7 days
        today = timezone.localdate()
        due_cutoff = today + timedelta(days=7)
        for loan in Loan.objects.filter(
            user=user, status=Loan.Status.ACTIVE, next_due_date__gte=today, next_due_date__lte=due_cutoff
        ):
            title = f"Loan EMI Due: {loan.name}"
            if not Notification.objects.filter(user=user, title=title, is_read=False).exists():
                NotificationService.create_notification(
                    user=user,
                    title=title,
                    message=f"EMI of {loan.emi_amount} is due on {loan.next_due_date.isoformat()}.",
                    category=Notification.Category.UPCOMING_PAYMENT,
                    priority=Notification.Priority.HIGH,
                    action_url="/loans/",
                )
                created += 1

        # 4. Completed savings goals
        for goal in SavingsGoal.objects.filter(user=user, status=SavingsGoal.Status.COMPLETED):
            title = f"Goal Achieved: {goal.name}"
            if not Notification.objects.filter(user=user, title=title).exists():
                NotificationService.create_notification(
                    user=user,
                    title=title,
                    message=f"Congratulations! You reached your savings target of {goal.target_amount}.",
                    category=Notification.Category.SAVINGS_GOAL,
                    priority=Notification.Priority.LOW,
                    action_url="/savings/",
                )
                created += 1

        return created

    @staticmethod
    def mark_all_read(user) -> int:
        """Mark all unread notifications as read for a user."""
        return Notification.objects.filter(user=user, is_read=False).update(
            is_read=True, read_at=timezone.now()
        )
