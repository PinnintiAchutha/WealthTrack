"""Tests for unified transactions, income, expenses, search, and calendar."""

from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from expenses.services import ExpenseService
from income.services import IncomeService
from transactions.models import ExpenseCategory, IncomeCategory, Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_record_income_and_expense_adjusts_balance(standard_user, checking_account, seeded_categories):
    sal_cat = IncomeCategory.objects.filter(name="Salary").first()
    gro_cat = ExpenseCategory.objects.filter(name="Groceries").first()

    inc = TransactionService.record_transaction(
        standard_user,
        checking_account,
        Transaction.TransactionType.INCOME,
        Decimal("3000.00"),
        "Paycheck",
        date(2026, 12, 1),
        income_category=sal_cat,
        source_name="Employer",
    )
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("8000.00")

    exp = TransactionService.record_transaction(
        standard_user,
        checking_account,
        Transaction.TransactionType.EXPENSE,
        Decimal("250.00"),
        "Weekly Groceries",
        date(2026, 12, 5),
        expense_category=gro_cat,
        merchant="FreshMart",
    )
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("7750.00")
    assert inc.category_name == "Salary"
    assert exp.category_name == "Groceries"


@pytest.mark.integration
def test_update_and_delete_transaction_reconciles_balance(standard_user, checking_account, seeded_categories):
    gro_cat = ExpenseCategory.objects.filter(name="Groceries").first()
    txn = TransactionService.record_transaction(
        standard_user,
        checking_account,
        Transaction.TransactionType.EXPENSE,
        Decimal("100.00"),
        "Test Expense",
        date(2026, 12, 10),
        expense_category=gro_cat,
    )
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("4900.00")

    TransactionService.update_transaction(txn, amount=Decimal("150.00"))
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("4850.00")

    TransactionService.delete_transaction(txn)
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("5000.00")


@pytest.mark.integration
def test_income_and_expense_summaries(standard_user, checking_account, seeded_categories):
    sal_cat = IncomeCategory.objects.filter(name="Salary").first()
    gro_cat = ExpenseCategory.objects.filter(name="Groceries").first()
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("4000.00"), "Salary", date(2026, 12, 1), income_category=sal_cat
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("320.00"), "Food", date(2026, 12, 3), expense_category=gro_cat, merchant="Mart"
    )

    inc_summary = IncomeService.get_monthly_summary(standard_user, year=2026, month=12)
    exp_summary = ExpenseService.get_monthly_summary(standard_user, year=2026, month=12)
    assert inc_summary["total_income"] == Decimal("4000.00")
    assert exp_summary["total_expenses"] == Decimal("320.00")
    assert exp_summary["by_merchant"][0]["merchant"] == "Mart"


@pytest.mark.integration
@pytest.mark.parametrize("url_name", [
    "income:list",
    "expenses:list",
    "transactions:global_search",
    "transactions:calendar",
])
def test_transaction_pages_render_200(web_client, seeded_categories, url_name):
    resp = web_client.get(reverse(url_name))
    assert resp.status_code == 200


@pytest.mark.api
def test_transaction_api_crud(api_client, checking_account, seeded_categories):
    gro_cat = ExpenseCategory.objects.filter(name="Groceries").first()
    resp = api_client.post(
        "/api/v1/transactions/",
        {
            "account": str(checking_account.id),
            "transaction_type": "expense",
            "amount": "75.50",
            "transaction_date": "2026-12-15",
            "title": "API Grocery Run",
            "expense_category": str(gro_cat.id),
            "merchant": "WholeFoods",
        },
        format="json",
    )
    assert resp.status_code == 201
    checking_account.refresh_from_db()
    assert checking_account.balance == Decimal("4924.50")
