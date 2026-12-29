"""Tests for SpendingAnomalyDetector."""

from datetime import date
from decimal import Decimal

import pytest

from analytics.anomalies import SpendingAnomalyDetector
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_detect_spending_anomalies(standard_user, checking_account):
    for idx, amt in enumerate(["20.00", "25.00", "22.00", "24.00", "21.00", "500.00"]):
        TransactionService.record_transaction(
            standard_user, checking_account, Transaction.TransactionType.EXPENSE,
            Decimal(amt), f"Expense {idx}", date(2026, 12, idx + 1)
        )

    anomalies = SpendingAnomalyDetector.detect_anomalies(standard_user, z_threshold=1.8)
    assert len(anomalies) == 1
    assert anomalies[0]["amount"] == 500.0
    assert anomalies[0]["z_score"] >= 1.8
