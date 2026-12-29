"""Business logic for recurring schedules, upcoming payments, and subscriptions."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone

from core.utils import quantize_money
from transactions.models import Transaction
from transactions.services import TransactionService

from .models import RecurringExecutionLog, RecurringTransaction


class RecurringService:
    """Service layer for recurring income, expenses, and subscriptions."""

    @staticmethod
    def compute_next_run_date(current_date: date, frequency: str) -> date:
        """Advance a date by the configured recurrence frequency."""
        if frequency == RecurringTransaction.Frequency.WEEKLY:
            return current_date + timedelta(days=7)
        if frequency == RecurringTransaction.Frequency.BIWEEKLY:
            return current_date + timedelta(days=14)
        if frequency == RecurringTransaction.Frequency.MONTHLY:
            return current_date + relativedelta(months=1)
        if frequency == RecurringTransaction.Frequency.QUARTERLY:
            return current_date + relativedelta(months=3)
        if frequency == RecurringTransaction.Frequency.YEARLY:
            return current_date + relativedelta(years=1)
        return current_date + relativedelta(months=1)

    @staticmethod
    @transaction.atomic
    def execute_recurring_item(item: RecurringTransaction, run_date: date | None = None) -> Transaction:
        """Execute a single recurring transaction and advance its next_run_date."""
        exec_date = run_date or item.next_run_date
        txn = TransactionService.record_transaction(
            user=item.user,
            account=item.account,
            transaction_type=item.transaction_type,
            amount=item.amount,
            title=item.title,
            transaction_date=exec_date,
            income_category=item.income_category,
            expense_category=item.expense_category,
            merchant=item.merchant_or_source if item.transaction_type == Transaction.TransactionType.EXPENSE else "",
            source_name=item.merchant_or_source if item.transaction_type == Transaction.TransactionType.INCOME else "",
            is_recurring_instance=True,
            notes=f"Auto-generated from recurring schedule: {item.title}",
        )
        item.last_run_date = exec_date
        next_date = RecurringService.compute_next_run_date(exec_date, item.frequency)
        if item.end_date and next_date > item.end_date:
            item.is_active = False
        item.next_run_date = next_date
        item.save(update_fields=["last_run_date", "next_run_date", "is_active", "updated_at"])

        RecurringExecutionLog.objects.create(
            recurring=item,
            generated_transaction=txn,
            executed_for_date=exec_date,
            status="success",
            message="Executed successfully.",
        )
        return txn

    @staticmethod
    def execute_due_transactions(user=None, as_of: date | None = None) -> int:
        """Execute all active, auto_execute recurring items due on or before as_of."""
        ref = as_of or timezone.localdate()
        qs = RecurringTransaction.objects.filter(
            is_active=True,
            auto_execute=True,
            next_run_date__lte=ref,
        ).select_related("account", "user", "income_category", "expense_category")
        if user is not None:
            qs = qs.filter(user=user)

        executed_count = 0
        for item in qs:
            RecurringService.execute_recurring_item(item, run_date=item.next_run_date)
            executed_count += 1
        return executed_count

    @staticmethod
    def get_upcoming_payments(user, days_ahead: int = 30):
        """Return active recurring transactions scheduled within the next N days."""
        today = timezone.localdate()
        cutoff = today + timedelta(days=days_ahead)
        return RecurringTransaction.objects.filter(
            user=user,
            is_active=True,
            next_run_date__gte=today,
            next_run_date__lte=cutoff,
        ).order_by("next_run_date")

    @staticmethod
    def get_subscription_summary(user) -> dict[str, Any]:
        """Calculate monthly and annualized cost of active subscriptions."""
        subs = list(
            RecurringTransaction.objects.filter(
                user=user,
                is_active=True,
                is_subscription=True,
                transaction_type=Transaction.TransactionType.EXPENSE,
            )
        )
        monthly_equiv = Decimal("0.00")
        multipliers = {
            RecurringTransaction.Frequency.WEEKLY: Decimal("4.3333"),
            RecurringTransaction.Frequency.BIWEEKLY: Decimal("2.1667"),
            RecurringTransaction.Frequency.MONTHLY: Decimal("1.0"),
            RecurringTransaction.Frequency.QUARTERLY: Decimal("0.3333"),
            RecurringTransaction.Frequency.YEARLY: Decimal("0.0833"),
        }
        for s in subs:
            monthly_equiv += s.amount * multipliers.get(s.frequency, Decimal("1.0"))

        return {
            "subscription_count": len(subs),
            "monthly_equivalent_cost": quantize_money(monthly_equiv),
            "annual_equivalent_cost": quantize_money(monthly_equiv * Decimal("12")),
            "subscriptions": subs,
        }
