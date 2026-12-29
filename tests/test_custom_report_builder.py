"""Tests for CustomReportBuilder."""

from datetime import date
from decimal import Decimal

import pytest

from reports.query_builder import CustomReportBuilder
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_custom_report_builder_grouping(standard_user, checking_account):
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("100.00"), "Card Spend", date(2026, 12, 1), payment_method=Transaction.PaymentMethod.CREDIT_CARD
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("50.00"), "Cash Spend", date(2026, 12, 2), payment_method=Transaction.PaymentMethod.CASH
    )

    rep = CustomReportBuilder.build_report(standard_user, group_by="payment_method", transaction_type="expense")
    assert rep["row_count"] == 2
    assert rep["grand_total"] == Decimal("150.00")
    assert rep["rows"][0]["group"] == Transaction.PaymentMethod.CREDIT_CARD
