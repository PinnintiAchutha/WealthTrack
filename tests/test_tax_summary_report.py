"""Tests for TaxSummaryReportService."""

from datetime import date
from decimal import Decimal

import pytest

from reports.tax_summary import TaxSummaryReportService
from transactions.models import IncomeCategory, Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_annual_tax_summary_report(standard_user, checking_account, seeded_categories):
    sal = IncomeCategory.objects.filter(name="Salary").first()
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("80000.00"), "Annual Salary", date(2026, 6, 15), income_category=sal
    )
    summary = TaxSummaryReportService.generate_annual_tax_summary(standard_user, year=2026)
    assert summary["is_estimate"] is True
    assert summary["gross_income"] == Decimal("80000.00")
    assert summary["estimated_tax_summary"]["estimated_tax"] > Decimal("0.00")
