"""Tests for SavingsOptimizerService."""

from datetime import date
from decimal import Decimal

import pytest

from savings.models import SavingsGoal
from savings.optimizer import SavingsOptimizerService
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_allocate_monthly_surplus_and_roundup(standard_user, checking_account):
    SavingsGoal.objects.create(
        user=standard_user, name="Emergency", target_amount=Decimal("1000.00"), priority=1
    )
    SavingsGoal.objects.create(
        user=standard_user, name="Vacation", target_amount=Decimal("1000.00"), priority=4
    )
    allocs = SavingsOptimizerService.allocate_monthly_surplus(standard_user, Decimal("700.00"))
    assert len(allocs) == 2
    assert allocs[0]["recommended_allocation"] > allocs[1]["recommended_allocation"]

    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("12.30"), "Coffee", date(2026, 12, 1)
    )
    roundup = SavingsOptimizerService.simulate_roundup_savings(standard_user, round_to=5)
    assert roundup["simulated_roundup_total"] == Decimal("2.70")
