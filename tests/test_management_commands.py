"""Tests for operational Django management commands."""

from decimal import Decimal

import pytest
from django.core.management import call_command
from django.utils import timezone

from recurring.models import RecurringTransaction
from transactions.models import Transaction


@pytest.mark.integration
def test_process_recurring_and_sync_alerts_commands(standard_user, checking_account, seeded_categories):
    today = timezone.localdate()
    RecurringTransaction.objects.create(
        user=standard_user,
        account=checking_account,
        title="Monthly Hosting",
        transaction_type=Transaction.TransactionType.EXPENSE,
        amount=Decimal("25.00"),
        frequency=RecurringTransaction.Frequency.MONTHLY,
        next_run_date=today,
        auto_execute=True,
    )
    call_command("process_recurring")
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("4975.00")

    call_command("sync_alerts")
