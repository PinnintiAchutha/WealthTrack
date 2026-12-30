"""Tests for SplitTransactionService."""

from datetime import date
from decimal import Decimal

import pytest

from core.exceptions import WealthTrackError
from transactions.models import ExpenseCategory
from transactions.split_service import SplitTransactionService


@pytest.mark.integration
def test_split_expense_records_all_lines_and_validates_sum(standard_user, checking_account, seeded_categories):
    gro = ExpenseCategory.objects.filter(name="Groceries").first()
    shop = ExpenseCategory.objects.filter(name="Shopping & Apparel").first()

    txns = SplitTransactionService.record_split_expense(
        standard_user,
        checking_account,
        Decimal("150.00"),
        date(2026, 12, 12),
        "SuperStore",
        [
            {"amount": Decimal("90.00"), "expense_category": gro, "title": "Food items"},
            {"amount": Decimal("60.00"), "expense_category": shop, "title": "Home goods"},
        ],
    )
    assert len(txns) == 2
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("4850.00")

    with pytest.raises(WealthTrackError):
        SplitTransactionService.record_split_expense(
            standard_user, checking_account, Decimal("100.00"), date(2026, 12, 12), "Store",
            [{"amount": Decimal("50.00"), "expense_category": gro}],
        )
