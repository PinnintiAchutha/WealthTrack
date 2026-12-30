"""Bulk transaction operations with atomic balance reconciliation."""

from django.db import transaction as db_transaction

from transactions.models import ExpenseCategory, Transaction, TransactionTag
from transactions.services import TransactionService


class BulkTransactionService:
    """Provides safe bulk re-categorization, tagging, and soft-deletion."""

    @staticmethod
    @db_transaction.atomic
    def bulk_assign_expense_category(user, transaction_ids: list, category: ExpenseCategory) -> int:
        """Re-categorize multiple expense transactions owned by user."""
        return Transaction.objects.filter(
            user=user,
            id__in=transaction_ids,
            transaction_type=Transaction.TransactionType.EXPENSE,
        ).update(expense_category=category)

    @staticmethod
    @db_transaction.atomic
    def bulk_add_tag(user, transaction_ids: list, tag: TransactionTag) -> int:
        """Attach a tag to multiple user transactions."""
        txns = Transaction.objects.filter(user=user, id__in=transaction_ids)
        count = 0
        for txn in txns:
            txn.tags.add(tag)
            count += 1
        return count

    @staticmethod
    @db_transaction.atomic
    def bulk_delete_transactions(user, transaction_ids: list) -> int:
        """Soft-delete multiple transactions and reverse their account balances."""
        txns = list(Transaction.objects.filter(user=user, id__in=transaction_ids).select_related("account"))
        for txn in txns:
            TransactionService.delete_transaction(txn)
        return len(txns)
