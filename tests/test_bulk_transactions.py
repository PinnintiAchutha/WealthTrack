"""Tests for BulkTransactionService."""

from datetime import date
from decimal import Decimal

import pytest

from transactions.bulk_ops import BulkTransactionService
from transactions.models import ExpenseCategory, Transaction, TransactionTag
from transactions.services import TransactionService


@pytest.mark.integration
def test_bulk_recategorize_tag_and_delete(standard_user, checking_account, seeded_categories):
    gro = ExpenseCategory.objects.filter(name="Groceries").first()
    din = ExpenseCategory.objects.filter(name="Dining Out").first()
    tag = TransactionTag.objects.create(user=standard_user, name="Reimbursable")

    t1 = TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("40.00"), "Item 1", date(2026, 12, 1), expense_category=gro
    )
    t2 = TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("60.00"), "Item 2", date(2026, 12, 2), expense_category=gro
    )

    updated = BulkTransactionService.bulk_assign_expense_category(standard_user, [t1.id, t2.id], din)
    assert updated == 2

    tagged = BulkTransactionService.bulk_add_tag(standard_user, [t1.id, t2.id], tag)
    assert tagged == 2
    assert t1.tags.filter(id=tag.id).exists()

    deleted = BulkTransactionService.bulk_delete_transactions(standard_user, [t1.id, t2.id])
    assert deleted == 2
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("5000.00")
