"""API tests for extended Transactions endpoints."""

from datetime import date
from decimal import Decimal

import pytest

from transactions.models import Transaction
from transactions.services import TransactionService


@pytest.mark.api
def test_transactions_extended_api_endpoints(api_client, standard_user, checking_account):
    cat_resp = api_client.post(
        "/api/v1/transactions/auto_categorize/",
        {"title": "FreshMart Groceries", "merchant": "FreshMart", "transaction_type": "expense"},
        format="json",
    )
    assert cat_resp.status_code == 200
    assert cat_resp.data["category"] == "Groceries"

    assert api_client.get("/api/v1/transactions/duplicates/").status_code == 200

    t = TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("25.00"), "Bulk Del", date(2026, 12, 1)
    )
    del_resp = api_client.post(
        "/api/v1/transactions/bulk_delete/",
        {"transaction_ids": [str(t.id)]},
        format="json",
    )
    assert del_resp.status_code == 200
    assert del_resp.data["deleted_count"] == 1
