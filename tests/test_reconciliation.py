"""Tests for AccountReconciliationService."""

from datetime import date
from decimal import Decimal

import pytest

from accounts.reconciliation import AccountReconciliationService, StatementLine
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_reconciliation_matches_and_flags_unmatched(standard_user, checking_account):
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("120.00"), "Internet Bill", date(2026, 12, 5)
    )
    checking_account.refresh_from_db()

    lines = [
        StatementLine(date(2026, 12, 6), Decimal("120.00"), "expense", "ISP"),
        StatementLine(date(2026, 12, 7), Decimal("45.00"), "expense", "Unrecorded Fee"),
    ]
    report = AccountReconciliationService.reconcile_account(
        checking_account, lines, statement_ending_balance=Decimal("4835.00")
    )
    assert report["matched_count"] == 1
    assert len(report["unmatched_statement_lines"]) == 1
    assert report["balance_discrepancy"] == Decimal("-45.00")
    assert report["is_reconciled"] is False
