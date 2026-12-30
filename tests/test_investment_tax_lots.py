"""Tests for FIFOTaxLotCalculator."""

from datetime import date
from decimal import Decimal

import pytest

from investments.models import Investment, InvestmentTransaction
from investments.services import InvestmentService
from investments.tax_lots import FIFOTaxLotCalculator


@pytest.mark.integration
def test_fifo_realized_capital_gain(standard_user):
    inv = Investment.objects.create(user=standard_user, name="BlueChip Stock")
    InvestmentService.record_transaction(
        standard_user, inv, InvestmentTransaction.ActionType.BUY, Decimal("10"), Decimal("100.00"),
        transaction_date=date(2026, 1, 1)
    )
    InvestmentService.record_transaction(
        standard_user, inv, InvestmentTransaction.ActionType.BUY, Decimal("10"), Decimal("150.00"),
        transaction_date=date(2026, 2, 1)
    )
    InvestmentService.record_transaction(
        standard_user, inv, InvestmentTransaction.ActionType.SELL, Decimal("15"), Decimal("200.00"),
        transaction_date=date(2026, 6, 1)
    )
    res = FIFOTaxLotCalculator.calculate_realized_gains(inv)
    # 10*100 + 5*150 = 1750 cost; proceeds = 15*200 = 3000; gain = 1250
    assert res["total_realized_gain"] == Decimal("1250.00")
