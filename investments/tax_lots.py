"""FIFO tax-lot capital gains calculator for investment sales."""

from collections import deque
from decimal import Decimal
from typing import Any

from core.utils import quantize_money
from investments.models import Investment, InvestmentTransaction


class FIFOTaxLotCalculator:
    """Computes realized capital gains/losses using First-In, First-Out (FIFO) lot matching."""

    @staticmethod
    def calculate_realized_gains(investment: Investment) -> dict[str, Any]:
        """Match BUY lots against SELL transactions chronologically using FIFO."""
        txns = list(
            investment.transactions.filter(
                action_type__in=[InvestmentTransaction.ActionType.BUY, InvestmentTransaction.ActionType.SELL]
            ).order_by("transaction_date", "created_at")
        )
        lots: deque[list[Decimal]] = deque()
        realized_events: list[dict[str, Any]] = []
        total_realized = Decimal("0.00")

        for t in txns:
            if t.action_type == InvestmentTransaction.ActionType.BUY:
                unit_cost = t.price_per_unit + (t.fees / t.quantity if t.quantity > 0 else Decimal("0"))
                lots.append([t.quantity, unit_cost])
            elif t.action_type == InvestmentTransaction.ActionType.SELL:
                qty_to_sell = t.quantity
                cost_basis_sold = Decimal("0.00")
                while qty_to_sell > Decimal("0") and lots:
                    lot_qty, lot_cost = lots[0]
                    matched = min(qty_to_sell, lot_qty)
                    cost_basis_sold += matched * lot_cost
                    qty_to_sell -= matched
                    lot_qty -= matched
                    if lot_qty <= Decimal("0"):
                        lots.popleft()
                    else:
                        lots[0][0] = lot_qty

                proceeds = (t.quantity * t.price_per_unit) - t.fees
                gain = quantize_money(proceeds - cost_basis_sold)
                total_realized += gain
                realized_events.append(
                    {
                        "sell_date": t.transaction_date.isoformat(),
                        "quantity": t.quantity,
                        "proceeds": quantize_money(proceeds),
                        "cost_basis": quantize_money(cost_basis_sold),
                        "realized_gain": gain,
                    }
                )

        return {
            "investment_name": investment.name,
            "total_realized_gain": quantize_money(total_realized),
            "events": realized_events,
        }
