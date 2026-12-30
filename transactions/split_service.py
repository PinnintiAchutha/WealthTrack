"""Split transaction service for dividing a single receipt across multiple categories."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.db import transaction as db_transaction

from accounts.models import Account
from core.exceptions import WealthTrackError
from core.utils import quantize_money
from transactions.models import ExpenseCategory, Transaction
from transactions.services import TransactionService


class SplitTransactionService:
    """Splits a multi-category receipt into linked ledger entries preserving total balance."""

    @staticmethod
    @db_transaction.atomic
    def record_split_expense(
        user,
        account: Account,
        total_amount: Decimal,
        transaction_date: date,
        merchant: str,
        splits: list[dict[str, Any]],
        payment_method: str = Transaction.PaymentMethod.DEBIT_CARD,
    ) -> list[Transaction]:
        """Validate that split amounts sum to total_amount and record each part."""
        if not splits:
            raise WealthTrackError("At least one split line is required.", code="empty_splits")

        expected_total = quantize_money(total_amount)
        split_sum = quantize_money(sum((Decimal(str(s["amount"])) for s in splits), Decimal("0.00")))
        if split_sum != expected_total:
            raise WealthTrackError(
                f"Split sum ({split_sum}) must equal total amount ({expected_total}).",
                code="split_mismatch",
            )

        created: list[Transaction] = []
        for idx, line in enumerate(splits, start=1):
            cat: ExpenseCategory | None = line.get("expense_category")
            txn = TransactionService.record_transaction(
                user=user,
                account=account,
                transaction_type=Transaction.TransactionType.EXPENSE,
                amount=Decimal(str(line["amount"])),
                title=line.get("title") or f"{merchant} (Split {idx}/{len(splits)})",
                transaction_date=transaction_date,
                expense_category=cat,
                payment_method=payment_method,
                merchant=merchant,
                notes=f"Split {idx}/{len(splits)} of {expected_total}",
            )
            created.append(txn)
        return created
