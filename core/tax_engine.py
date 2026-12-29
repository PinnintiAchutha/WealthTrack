"""Offline progressive income and capital gains tax estimation engine.

All tax brackets are local reference schedules for planning estimates only.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from core.utils import quantize_money


@dataclass(frozen=True)
class TaxBracket:
    """Represents a single marginal tax bracket."""

    upper_bound: Decimal | None  # None indicates top open-ended bracket
    rate_pct: Decimal


PROGRESSIVE_SCHEDULES: dict[str, dict[str, Any]] = {
    "US_SINGLE": {
        "currency": "USD",
        "standard_deduction": Decimal("14600.00"),
        "brackets": [
            TaxBracket(Decimal("11600.00"), Decimal("10.0")),
            TaxBracket(Decimal("47150.00"), Decimal("12.0")),
            TaxBracket(Decimal("100525.00"), Decimal("22.0")),
            TaxBracket(Decimal("191950.00"), Decimal("24.0")),
            TaxBracket(Decimal("243725.00"), Decimal("32.0")),
            TaxBracket(Decimal("609350.00"), Decimal("35.0")),
            TaxBracket(None, Decimal("37.0")),
        ],
    },
    "US_MARRIED": {
        "currency": "USD",
        "standard_deduction": Decimal("29200.00"),
        "brackets": [
            TaxBracket(Decimal("23200.00"), Decimal("10.0")),
            TaxBracket(Decimal("94300.00"), Decimal("12.0")),
            TaxBracket(Decimal("201050.00"), Decimal("22.0")),
            TaxBracket(Decimal("383900.00"), Decimal("24.0")),
            TaxBracket(Decimal("487450.00"), Decimal("32.0")),
            TaxBracket(Decimal("731200.00"), Decimal("35.0")),
            TaxBracket(None, Decimal("37.0")),
        ],
    },
    "IN_NEW_REGIME": {
        "currency": "INR",
        "standard_deduction": Decimal("75000.00"),
        "brackets": [
            TaxBracket(Decimal("300000.00"), Decimal("0.0")),
            TaxBracket(Decimal("700000.00"), Decimal("5.0")),
            TaxBracket(Decimal("1000000.00"), Decimal("10.0")),
            TaxBracket(Decimal("1200000.00"), Decimal("15.0")),
            TaxBracket(Decimal("1500000.00"), Decimal("20.0")),
            TaxBracket(None, Decimal("30.0")),
        ],
    },
    "UK_STANDARD": {
        "currency": "GBP",
        "standard_deduction": Decimal("12570.00"),
        "brackets": [
            TaxBracket(Decimal("37700.00"), Decimal("20.0")),
            TaxBracket(Decimal("125140.00"), Decimal("40.0")),
            TaxBracket(None, Decimal("45.0")),
        ],
    },
}


class OfflineTaxEstimator:
    """Computes local planning estimates for income tax and capital gains."""

    @staticmethod
    def estimate_income_tax(
        gross_annual_income: Decimal,
        regime: str = "US_SINGLE",
        additional_deductions: Decimal = Decimal("0.00"),
    ) -> dict[str, Any]:
        """Calculate marginal, effective, and bracket-by-bracket estimated tax."""
        schedule = PROGRESSIVE_SCHEDULES.get(regime, PROGRESSIVE_SCHEDULES["US_SINGLE"])
        gross = max(Decimal("0.00"), quantize_money(gross_annual_income))
        std_ded = schedule["standard_deduction"]
        total_ded = quantize_money(std_ded + max(Decimal("0.00"), quantize_money(additional_deductions)))
        taxable_income = max(Decimal("0.00"), quantize_money(gross - total_ded))

        total_tax = Decimal("0.00")
        prev_limit = Decimal("0.00")
        marginal_rate = Decimal("0.00")
        breakdown: list[dict[str, Any]] = []

        for bracket in schedule["brackets"]:
            if taxable_income <= prev_limit:
                break
            if bracket.upper_bound is None:
                slice_amt = taxable_income - prev_limit
            else:
                slice_amt = min(taxable_income, bracket.upper_bound) - prev_limit
            if slice_amt > Decimal("0.00"):
                tax_in_bracket = quantize_money(slice_amt * (bracket.rate_pct / Decimal("100.0")))
                total_tax += tax_in_bracket
                marginal_rate = bracket.rate_pct
                breakdown.append(
                    {
                        "from": prev_limit,
                        "to": bracket.upper_bound,
                        "rate_pct": bracket.rate_pct,
                        "taxable_slice": quantize_money(slice_amt),
                        "tax": tax_in_bracket,
                    }
                )
            if bracket.upper_bound is not None:
                prev_limit = bracket.upper_bound

        effective_rate = (
            quantize_money((total_tax / gross) * Decimal("100.00"))
            if gross > Decimal("0.00")
            else Decimal("0.00")
        )
        net_after_tax = quantize_money(gross - total_tax)

        return {
            "is_estimate": True,
            "regime": regime,
            "currency": schedule["currency"],
            "gross_income": gross,
            "total_deductions": total_ded,
            "taxable_income": taxable_income,
            "estimated_tax": quantize_money(total_tax),
            "effective_rate_pct": effective_rate,
            "marginal_rate_pct": marginal_rate,
            "net_after_tax": net_after_tax,
            "monthly_take_home": quantize_money(net_after_tax / Decimal("12")),
            "breakdown": breakdown,
        }

    @staticmethod
    def estimate_capital_gains_tax(
        cost_basis: Decimal,
        sale_proceeds: Decimal,
        holding_days: int,
        short_term_rate_pct: Decimal = Decimal("22.0"),
        long_term_rate_pct: Decimal = Decimal("15.0"),
    ) -> dict[str, Any]:
        """Estimate short-term vs long-term capital gains tax locally."""
        gain = quantize_money(sale_proceeds - cost_basis)
        if gain <= Decimal("0.00"):
            return {
                "is_estimate": True,
                "capital_gain": gain,
                "term": "long_term" if holding_days >= 365 else "short_term",
                "tax_rate_pct": Decimal("0.00"),
                "estimated_tax": Decimal("0.00"),
                "net_proceeds": quantize_money(sale_proceeds),
            }
        is_long_term = holding_days >= 365
        rate = long_term_rate_pct if is_long_term else short_term_rate_pct
        tax = quantize_money(gain * (rate / Decimal("100.0")))
        return {
            "is_estimate": True,
            "capital_gain": gain,
            "term": "long_term" if is_long_term else "short_term",
            "tax_rate_pct": rate,
            "estimated_tax": tax,
            "net_proceeds": quantize_money(sale_proceeds - tax),
        }
