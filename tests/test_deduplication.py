"""Tests for TransactionDeduplicationService."""

from datetime import date
from decimal import Decimal

import pytest

from transactions.deduplication import TransactionDeduplicationService
from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_find_potential_duplicates(standard_user, checking_account):
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("49.99"), "Cloud Hosting Plan", date(2026, 12, 10), merchant="HostCo"
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("49.99"), "Cloud Hosting Plan", date(2026, 12, 11), merchant="HostCo"
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("49.99"), "Different Store", date(2026, 12, 11), merchant="Grocery"
    )

    dups = TransactionDeduplicationService.find_potential_duplicates(standard_user)
    assert len(dups) == 1
    assert dups[0]["similarity"] == 1.0
