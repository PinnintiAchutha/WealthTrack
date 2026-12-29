"""Business logic for unified transactions, filtering, search, and calendar."""

from datetime import date
from decimal import Decimal
import logging
from typing import Any

from django.db import transaction as db_transaction
from django.db.models import Q, QuerySet

from accounts.models import Account
from accounts.services import AccountService
from core.exceptions import WealthTrackError
from core.utils import quantize_money

from .models import ExpenseCategory, IncomeCategory, Transaction, TransactionTag

logger = logging.getLogger("wealthtrack")


class TransactionService:
    """Service layer for recording, updating, reversing, and querying transactions."""

    @staticmethod
    @db_transaction.atomic
    def record_transaction(
        user,
        account: Account,
        transaction_type: str,
        amount: Decimal,
        title: str,
        transaction_date: date,
        income_category: IncomeCategory | None = None,
        expense_category: ExpenseCategory | None = None,
        payment_method: str = Transaction.PaymentMethod.BANK_TRANSFER,
        merchant: str = "",
        source_name: str = "",
        reference_number: str = "",
        description: str = "",
        notes: str = "",
        tags: list[TransactionTag] | None = None,
        is_recurring_instance: bool = False,
    ) -> Transaction:
        """Create a transaction and atomically update the linked account balance."""
        if account.user_id != user.id:
            raise WealthTrackError("Selected account does not belong to you.", code="ownership_error")

        amt = quantize_money(amount)
        if amt <= Decimal("0.00"):
            raise WealthTrackError("Transaction amount must be positive.", code="invalid_amount")

        txn = Transaction.objects.create(
            user=user,
            account=account,
            transaction_type=transaction_type,
            amount=amt,
            transaction_date=transaction_date,
            title=title.strip(),
            description=description,
            income_category=income_category if transaction_type == Transaction.TransactionType.INCOME else None,
            expense_category=expense_category if transaction_type == Transaction.TransactionType.EXPENSE else None,
            payment_method=payment_method,
            merchant=merchant.strip(),
            source_name=source_name.strip(),
            reference_number=reference_number.strip(),
            notes=notes,
            is_recurring_instance=is_recurring_instance,
        )
        if tags:
            txn.tags.set(tags)

        delta = amt if transaction_type == Transaction.TransactionType.INCOME else -amt
        AccountService.adjust_balance(account, delta)
        logger.info("Recorded %s transaction '%s' (%s) for %s", transaction_type, txn.title, amt, user.email)
        return txn

    @staticmethod
    @db_transaction.atomic
    def update_transaction(txn: Transaction, **updates: Any) -> Transaction:
        """Update a transaction and reconcile account balance differences."""
        old_signed = (
            txn.amount if txn.transaction_type == Transaction.TransactionType.INCOME else -txn.amount
        )
        old_account = txn.account

        allowed = {
            "account",
            "amount",
            "transaction_date",
            "title",
            "description",
            "income_category",
            "expense_category",
            "payment_method",
            "merchant",
            "source_name",
            "reference_number",
            "notes",
        }
        for key, value in updates.items():
            if key in allowed:
                setattr(txn, key, value)

        txn.amount = quantize_money(txn.amount)
        txn.save()

        new_signed = (
            txn.amount if txn.transaction_type == Transaction.TransactionType.INCOME else -txn.amount
        )
        if old_account.pk == txn.account.pk:
            diff = new_signed - old_signed
            if diff != Decimal("0.00"):
                AccountService.adjust_balance(txn.account, diff)
        else:
            AccountService.adjust_balance(old_account, -old_signed)
            AccountService.adjust_balance(txn.account, new_signed)

        return txn

    @staticmethod
    @db_transaction.atomic
    def delete_transaction(txn: Transaction) -> None:
        """Soft-delete a transaction and reverse its balance impact."""
        signed = txn.amount if txn.transaction_type == Transaction.TransactionType.INCOME else -txn.amount
        AccountService.adjust_balance(txn.account, -signed)
        txn.soft_delete()

    @staticmethod
    def filter_transactions(
        user,
        transaction_type: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        account_id: str | None = None,
        category_id: str | None = None,
        payment_method: str | None = None,
        search_query: str | None = None,
        min_amount: Decimal | None = None,
        max_amount: Decimal | None = None,
    ) -> QuerySet[Transaction]:
        """Return filtered transactions with select_related optimizations."""
        qs = Transaction.objects.filter(user=user).select_related(
            "account", "income_category", "expense_category"
        )
        if transaction_type:
            qs = qs.filter(transaction_type=transaction_type)
        if start_date:
            qs = qs.filter(transaction_date__gte=start_date)
        if end_date:
            qs = qs.filter(transaction_date__lte=end_date)
        if account_id:
            qs = qs.filter(account_id=account_id)
        if category_id:
            qs = qs.filter(Q(income_category_id=category_id) | Q(expense_category_id=category_id))
        if payment_method:
            qs = qs.filter(payment_method=payment_method)
        if min_amount is not None:
            qs = qs.filter(amount__gte=min_amount)
        if max_amount is not None:
            qs = qs.filter(amount__lte=max_amount)
        if search_query:
            q = search_query.strip()
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(description__icontains=q)
                | Q(merchant__icontains=q)
                | Q(source_name__icontains=q)
                | Q(reference_number__icontains=q)
            )
        return qs

    @staticmethod
    def get_available_income_categories(user) -> QuerySet[IncomeCategory]:
        """Return system and user-specific income categories."""
        return IncomeCategory.objects.filter(Q(is_system=True) | Q(user=user)).order_by("name")

    @staticmethod
    def get_available_expense_categories(user) -> QuerySet[ExpenseCategory]:
        """Return system and user-specific expense categories."""
        return ExpenseCategory.objects.filter(Q(is_system=True) | Q(user=user)).order_by("name")
