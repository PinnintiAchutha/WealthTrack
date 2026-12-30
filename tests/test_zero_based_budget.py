"""Tests for ZeroBasedBudgetAllocator."""

from decimal import Decimal

import pytest

from budgets.zero_based import ZeroBasedBudgetAllocator


@pytest.mark.unit
def test_zero_based_budget_balanced_and_imbalanced():
    balanced = ZeroBasedBudgetAllocator.evaluate_plan(
        Decimal("5000.00"),
        [
            {"name": "Rent", "bucket": "expenses", "amount": Decimal("2000.00")},
            {"name": "Food", "bucket": "expenses", "amount": Decimal("1000.00")},
            {"name": "Loan", "bucket": "debt", "amount": Decimal("500.00")},
            {"name": "Emergency", "bucket": "savings", "amount": Decimal("1500.00")},
        ],
    )
    assert balanced["is_zero_based_balanced"] is True
    assert balanced["unassigned_amount"] == Decimal("0.00")

    over = ZeroBasedBudgetAllocator.evaluate_plan(
        Decimal("1000.00"),
        [{"name": "Rent", "bucket": "expenses", "amount": Decimal("1200.00")}],
    )
    assert over["status"] == "over_allocated"
    assert over["unassigned_amount"] == Decimal("-200.00")
