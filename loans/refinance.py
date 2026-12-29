"""Loan prepayment and refinance break-even simulator."""

from decimal import Decimal
from typing import Any

from core.utils import quantize_money
from loans.services import LoanService


class LoanRefinanceSimulator:
    """Simulates extra monthly prepayments and loan refinancing scenarios."""

    @staticmethod
    def simulate_prepayment(
        outstanding_balance: Decimal,
        annual_interest_rate: Decimal,
        remaining_months: int,
        extra_monthly_payment: Decimal,
    ) -> dict[str, Any]:
        """Compare baseline payoff vs accelerated payoff with extra monthly principal."""
        base_sched = LoanService.generate_amortization_schedule(
            outstanding_balance, annual_interest_rate, remaining_months
        )
        base_interest = sum((row["interest"] for row in base_sched), Decimal("0.00"))
        base_emi = LoanService.calculate_emi(outstanding_balance, annual_interest_rate, remaining_months)

        balance = quantize_money(outstanding_balance)
        monthly_rate = (Decimal(str(annual_interest_rate)) / Decimal("100.00")) / Decimal("12")
        extra = quantize_money(extra_monthly_payment)

        accel_months = 0
        accel_interest = Decimal("0.00")
        while balance > Decimal("0.00") and accel_months < remaining_months + 12:
            accel_months += 1
            interest = quantize_money(balance * monthly_rate)
            accel_interest += interest
            total_payment = base_emi + extra
            principal_paid = min(balance, max(Decimal("0.00"), total_payment - interest))
            if principal_paid <= Decimal("0.00"):
                break
            balance = quantize_money(balance - principal_paid)

        return {
            "baseline_months": len(base_sched),
            "accelerated_months": accel_months,
            "months_saved": max(0, len(base_sched) - accel_months),
            "baseline_interest": quantize_money(base_interest),
            "accelerated_interest": quantize_money(accel_interest),
            "interest_saved": quantize_money(max(Decimal("0.00"), base_interest - accel_interest)),
        }

    @staticmethod
    def compare_refinance(
        outstanding_balance: Decimal,
        current_rate_pct: Decimal,
        remaining_months: int,
        new_rate_pct: Decimal,
        new_tenure_months: int,
        closing_costs: Decimal = Decimal("0.00"),
    ) -> dict[str, Any]:
        """Evaluate whether refinancing saves money after closing costs."""
        cur_emi = LoanService.calculate_emi(outstanding_balance, current_rate_pct, remaining_months)
        cur_sched = LoanService.generate_amortization_schedule(
            outstanding_balance, current_rate_pct, remaining_months
        )
        cur_total_interest = sum((r["interest"] for r in cur_sched), Decimal("0.00"))

        new_emi = LoanService.calculate_emi(outstanding_balance, new_rate_pct, new_tenure_months)
        new_sched = LoanService.generate_amortization_schedule(
            outstanding_balance, new_rate_pct, new_tenure_months
        )
        new_total_interest = sum((r["interest"] for r in new_sched), Decimal("0.00"))

        monthly_savings = quantize_money(cur_emi - new_emi)
        net_lifetime_savings = quantize_money(cur_total_interest - new_total_interest - closing_costs)
        break_even_months = (
            int((closing_costs / monthly_savings).to_integral_value())
            if monthly_savings > Decimal("0.00") and closing_costs > Decimal("0.00")
            else (0 if closing_costs == Decimal("0.00") and monthly_savings > Decimal("0.00") else None)
        )

        return {
            "current_emi": cur_emi,
            "new_emi": new_emi,
            "monthly_emi_savings": monthly_savings,
            "current_remaining_interest": quantize_money(cur_total_interest),
            "new_total_interest": quantize_money(new_total_interest),
            "closing_costs": quantize_money(closing_costs),
            "net_lifetime_savings": net_lifetime_savings,
            "break_even_months": break_even_months,
            "is_beneficial": net_lifetime_savings > Decimal("0.00"),
        }
