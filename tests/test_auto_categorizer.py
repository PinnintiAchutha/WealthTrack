"""Tests for TransactionAutoCategorizer."""

import pytest

from transactions.categorizer import TransactionAutoCategorizer


@pytest.mark.unit
@pytest.mark.parametrize("title,merchant,txn_type,expected_cat", [
    ("Weekly groceries", "FreshMart", "expense", "Groceries"),
    ("Morning latte", "Starbucks", "expense", "Dining Out"),
    ("Monthly apartment rent", "Oakwood", "expense", "Housing & Rent"),
    ("Fiber broadband", "City Telecom", "expense", "Utilities & Internet"),
    ("Monthly payroll", "TechCorp", "income", "Salary"),
    ("Client invoice #42", "Advisory", "income", "Freelance"),
])
def test_default_auto_categorization(title, merchant, txn_type, expected_cat):
    cat = TransactionAutoCategorizer()
    res = cat.suggest_category(title, merchant, txn_type)
    assert res["category"] == expected_cat
    assert res["confidence"] >= 0.80


@pytest.mark.unit
def test_custom_rule_overrides_default():
    cat = TransactionAutoCategorizer(custom_rules={"Pet Care": ("vet", "petco")})
    res = cat.suggest_category("Annual checkup", "City Vet Clinic", "expense")
    assert res["category"] == "Pet Care"
    assert res["confidence"] == 0.95
