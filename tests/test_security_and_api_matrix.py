"""Comprehensive security, RBAC, IDOR isolation, API, and financial matrix tests."""

from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import Account
from accounts.services import AccountService
from budgets.models import Budget
from core.calculators import FinancialCalculators
from core.utils import format_currency, quantize_money
from core.validators import SUPPORTED_CURRENCIES, sanitize_csv_cell
from investments.models import Investment
from loans.models import Loan
from loans.services import LoanService
from recurring.models import RecurringTransaction
from savings.models import SavingsGoal
from transactions.models import Transaction
from transactions.services import TransactionService


PROTECTED_WEB_ROUTES = [
    "dashboard:index",
    "accounts:list",
    "income:list",
    "expenses:list",
    "budgets:list",
    "savings:list",
    "investments:list",
    "loans:list",
    "recurring:list",
    "analytics:index",
    "forecasting:index",
    "reports:index",
    "notifications:list",
    "audit:trail",
    "authentication:profile_settings",
    "transactions:global_search",
    "transactions:calendar",
    "administration:dashboard",
]


@pytest.mark.security
@pytest.mark.parametrize("url_name", PROTECTED_WEB_ROUTES)
def test_unauthenticated_web_routes_redirect(client, url_name):
    resp = client.get(reverse(url_name))
    assert resp.status_code == 302


PROTECTED_API_ENDPOINTS = [
    "/api/v1/auth/me/",
    "/api/v1/accounts/",
    "/api/v1/accounts/summary/",
    "/api/v1/transactions/",
    "/api/v1/transactions/income-categories/",
    "/api/v1/transactions/expense-categories/",
    "/api/v1/transactions/tags/",
    "/api/v1/income/summary/",
    "/api/v1/expenses/summary/",
    "/api/v1/budgets/",
    "/api/v1/budgets/comparison/",
    "/api/v1/budgets/alerts/",
    "/api/v1/savings/",
    "/api/v1/savings/emergency_fund/",
    "/api/v1/investments/",
    "/api/v1/investments/summary/",
    "/api/v1/loans/",
    "/api/v1/recurring/",
    "/api/v1/dashboard/summary/",
    "/api/v1/analytics/overview/",
    "/api/v1/forecasting/predict/",
    "/api/v1/notifications/",
    "/api/v1/audit/logs/",
    "/api/v1/audit/activity/",
    "/api/v1/admin/stats/",
]


@pytest.mark.security
@pytest.mark.parametrize("endpoint", PROTECTED_API_ENDPOINTS)
def test_unauthenticated_api_endpoints_rejected(db, endpoint):
    anon = APIClient()
    resp = anon.get(endpoint)
    assert resp.status_code in (401, 403)


@pytest.mark.api
@pytest.mark.parametrize("endpoint", [e for e in PROTECTED_API_ENDPOINTS if e != "/api/v1/admin/stats/"])
def test_authenticated_api_endpoints_return_200(api_client, endpoint):
    resp = api_client.get(endpoint)
    assert resp.status_code == 200


@pytest.mark.security
def test_non_admin_denied_admin_stats_api(api_client):
    resp = api_client.get("/api/v1/admin/stats/")
    assert resp.status_code == 403


@pytest.mark.security
def test_admin_allowed_admin_stats_api(admin_user):
    client = APIClient()
    client.force_authenticate(user=admin_user)
    resp = client.get("/api/v1/admin/stats/")
    assert resp.status_code == 200
    assert resp.data["health"]["status"] == "healthy"


@pytest.mark.security
def test_cross_user_idor_isolation(api_client, second_user):
    other_acc = AccountService.create_account(second_user, name="Secret Bank", balance=Decimal("9999.00"))
    other_budget = Budget.objects.create(user=second_user, name="Secret Budget", limit_amount=Decimal("500.00"))
    other_goal = SavingsGoal.objects.create(user=second_user, name="Secret Goal", target_amount=Decimal("1000.00"))
    other_inv = Investment.objects.create(user=second_user, name="Secret Stock")
    other_loan = Loan.objects.create(
        user=second_user, name="Secret Loan", principal_amount=Decimal("1000.00"), outstanding_balance=Decimal("900.00")
    )
    other_rec = RecurringTransaction.objects.create(
        user=second_user, account=other_acc, title="Secret Sub", amount=Decimal("10.00")
    )
    other_txn = TransactionService.record_transaction(
        second_user, other_acc, Transaction.TransactionType.EXPENSE, Decimal("25.00"), "Secret Coffee", date(2026, 12, 1)
    )

    for url in [
        f"/api/v1/accounts/{other_acc.id}/",
        f"/api/v1/budgets/{other_budget.id}/",
        f"/api/v1/savings/{other_goal.id}/",
        f"/api/v1/investments/{other_inv.id}/",
        f"/api/v1/loans/{other_loan.id}/",
        f"/api/v1/recurring/{other_rec.id}/",
        f"/api/v1/transactions/{other_txn.id}/",
    ]:
        assert api_client.get(url).status_code == 404


@pytest.mark.api
def test_openapi_schema_and_docs_available(api_client):
    assert api_client.get("/api/schema/").status_code == 200
    assert api_client.get("/api/docs/").status_code == 200


@pytest.mark.unit
@pytest.mark.parametrize("principal", [1000, 5000, 10000, 25000, 50000, 100000])
@pytest.mark.parametrize("rate", [0, 4, 6, 8, 10, 12, 15])
@pytest.mark.parametrize("tenure", [6, 12, 24, 36, 60])
def test_emi_matrix_consistency(principal, rate, tenure):
    emi = LoanService.calculate_emi(Decimal(principal), Decimal(rate), tenure)
    assert emi > Decimal("0.00")
    if rate == 0:
        assert abs((emi * tenure) - Decimal(principal)) <= Decimal("0.50")
    else:
        assert emi * tenure >= Decimal(principal)


@pytest.mark.unit
@pytest.mark.parametrize("currency", sorted(SUPPORTED_CURRENCIES))
@pytest.mark.parametrize("amount", [Decimal("0.00"), Decimal("12.34"), Decimal("-99.99"), Decimal("1000000.50")])
def test_currency_formatting_matrix(currency, amount):
    formatted = format_currency(amount, currency)
    assert isinstance(formatted, str)
    assert len(formatted) >= 4


@pytest.mark.unit
@pytest.mark.parametrize("prefix", ["=", "+", "-", "@", "\t", "\r"])
@pytest.mark.parametrize("payload", ["SUM(A1)", "1+1", "cmd|calc"])
def test_csv_injection_sanitization_matrix(prefix, payload):
    sanitized = sanitize_csv_cell(f"{prefix}{payload}")
    assert sanitized.startswith("'")


@pytest.mark.unit
@pytest.mark.parametrize("rate", [Decimal("2.00"), Decimal("5.00"), Decimal("7.50"), Decimal("10.00"), Decimal("12.00")])
@pytest.mark.parametrize("years", [1, 5, 10, 15, 20, 30])
def test_compound_interest_monotonic_growth(rate, years):
    res1 = FinancialCalculators.compound_interest(Decimal("1000.00"), rate, years)
    res2 = FinancialCalculators.compound_interest(Decimal("1000.00"), rate, years + 1)
    assert res2["future_value"] > res1["future_value"]
    assert quantize_money(res1["future_value"]) == res1["future_value"]
