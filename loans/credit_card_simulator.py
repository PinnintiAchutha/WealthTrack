"""Credit card minimum-payment trap vs fixed-payment payoff simulator."""

from decimal import Decimal
from typing import Any

from core.utils import quantize_money


class CreditCardPayoffSimulator:
    """Compares minimum-payment schedules against fixed monthly payments."""

    @staticmethod
    def simulate_payoff(
        balance: Decimal,
        apr_pct: Decimal,
        min_payment_pct: Decimal = Decimal("2.0"),
        min_floor: Decimal = Decimal("25.00"),
        fixed_monthly_payment: Decimal | None = None,
    ) -> dict[str, Any]:
        """Simulate months to payoff and total interest under minimum vs fixed payments."""
        def _run(use_fixed: bool) -> tuple[int, Decimal]:
            bal = float(balance)
            r_m = float(apr_pct) / 100.0 / 12.0
            months = 0
            total_int = 0.0
            while bal > 0.01 and months < 600:
                months += 1
                interest = bal * r_m
                total_int += interest
                bal += interest
                if use_fixed and fixed_monthly_payment:
                    pay = float(fixed_monthly_payment)
                else:
                    pay = max(float(min_floor), bal * (float(min_payment_pct) / 100.0))
                pay = min(bal, pay)
                bal -= pay
            return months, quantize_money(total_int)

        min_months, min_interest = _run(use_fixed=False)
        fixed_months, fixed_interest = _run(use_fixed=True) if fixed_monthly_payment else (min_months, min_interest)

        return {
            "minimum_payment_months": min_months,
            "minimum_payment_total_interest": min_interest,
            "fixed_payment_months": fixed_months,
            "fixed_payment_total_interest": fixed_interest,
            "months_saved": max(0, min_months - fixed_months),
            "interest_saved": quantize_money(max(Decimal("0.00"), min_interest - fixed_interest)),
        }
