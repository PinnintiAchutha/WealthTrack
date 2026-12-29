"""Advanced offline portfolio analytics: CAGR, XIRR, and target rebalancing."""

from datetime import date
from decimal import Decimal
from typing import Any

from core.utils import quantize_money
from investments.services import InvestmentService


class InvestmentAnalyticsService:
    """Computes time-weighted/money-weighted returns and rebalancing plans locally."""

    @staticmethod
    def calculate_cagr(initial_value: Decimal, final_value: Decimal, years: float) -> Decimal:
        """Compute Compound Annual Growth Rate (%)."""
        if initial_value <= Decimal("0.00") or final_value <= Decimal("0.00") or years <= 0:
            return Decimal("0.00")
        ratio = float(final_value) / float(initial_value)
        cagr = ((ratio ** (1.0 / years)) - 1.0) * 100.0
        return quantize_money(cagr)

    @staticmethod
    def calculate_xirr(cash_flows: list[tuple[date, float]], guess: float = 0.1) -> float | None:
        """Compute annualized XIRR using Newton-Raphson for irregular cash flow dates.

        Negative amounts represent outflows (investments), positive represent inflows/current value.
        """
        if len(cash_flows) < 2:
            return None
        has_pos = any(amt > 0 for _, amt in cash_flows)
        has_neg = any(amt < 0 for _, amt in cash_flows)
        if not (has_pos and has_neg):
            return None

        d0 = min(d for d, _ in cash_flows)
        rate = guess
        for _ in range(100):
            npv = 0.0
            d_npv = 0.0
            for dt, amt in cash_flows:
                t = (dt - d0).days / 365.0
                if rate <= -1.0:
                    rate = -0.99
                denom = (1.0 + rate) ** t
                npv += amt / denom
                if t != 0:
                    d_npv -= t * amt / ((1.0 + rate) ** (t + 1.0))
            if abs(npv) < 1e-6:
                return round(rate * 100.0, 2)
            if abs(d_npv) < 1e-10:
                break
            rate = rate - (npv / d_npv)
        return round(rate * 100.0, 2)

    @staticmethod
    def compute_rebalancing_plan(
        user,
        target_weights_pct: dict[str, Decimal],
    ) -> dict[str, Any]:
        """Recommend buy/sell amounts to align current portfolio with target asset class weights."""
        summary = InvestmentService.get_portfolio_summary(user)
        total_val = summary["total_value"]
        current_by_class = {row["asset_class"]: row["value"] for row in summary["allocation"]}

        all_classes = sorted(set(current_by_class.keys()) | set(target_weights_pct.keys()))
        actions: list[dict[str, Any]] = []
        for cls_name in all_classes:
            cur_val = current_by_class.get(cls_name, Decimal("0.00"))
            target_pct = Decimal(str(target_weights_pct.get(cls_name, Decimal("0.00"))))
            target_val = quantize_money(total_val * (target_pct / Decimal("100.00")))
            delta = quantize_money(target_val - cur_val)
            actions.append(
                {
                    "asset_class": cls_name,
                    "current_value": cur_val,
                    "target_pct": target_pct,
                    "target_value": target_val,
                    "action": "BUY" if delta > Decimal("0.00") else ("SELL" if delta < Decimal("0.00") else "HOLD"),
                    "adjustment_amount": abs(delta),
                }
            )
        return {"total_portfolio_value": total_val, "actions": actions}
