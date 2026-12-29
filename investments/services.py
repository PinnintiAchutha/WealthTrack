"""Business logic for investment portfolio tracking, cost basis, P&L, and allocation."""

from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from core.exceptions import WealthTrackError
from core.utils import quantize_money

from .models import Investment, InvestmentTransaction, PortfolioValuationSnapshot


class InvestmentService:
    """Service layer for manual investment portfolio management."""

    @staticmethod
    @transaction.atomic
    def record_transaction(
        user,
        investment: Investment,
        action_type: str,
        quantity: Decimal,
        price_per_unit: Decimal,
        fees: Decimal = Decimal("0.00"),
        transaction_date: date | None = None,
        notes: str = "",
    ) -> InvestmentTransaction:
        """Record a buy/sell/dividend/interest event and update weighted average cost basis."""
        qty = Decimal(str(quantity))
        price = Decimal(str(price_per_unit))
        fee = Decimal(str(fees))

        if action_type == InvestmentTransaction.ActionType.BUY:
            old_cost = investment.quantity * investment.average_buy_price
            new_cost = (qty * price) + fee
            total_qty = investment.quantity + qty
            if total_qty > Decimal("0"):
                investment.average_buy_price = (old_cost + new_cost) / total_qty
            investment.quantity = total_qty
            if investment.current_manual_price == Decimal("0"):
                investment.current_manual_price = price
        elif action_type == InvestmentTransaction.ActionType.SELL:
            if qty > investment.quantity:
                raise WealthTrackError(
                    f"Cannot sell {qty} units; only {investment.quantity} held.",
                    code="insufficient_units",
                )
            investment.quantity = investment.quantity - qty

        investment.save()
        txn = InvestmentTransaction.objects.create(
            user=user,
            investment=investment,
            action_type=action_type,
            quantity=qty,
            price_per_unit=price,
            fees=fee,
            transaction_date=transaction_date or timezone.localdate(),
            notes=notes,
        )
        InvestmentService.record_snapshot(user)
        return txn

    @staticmethod
    def update_manual_valuation(investment: Investment, new_price: Decimal) -> Investment:
        """Update manually entered valuation price and snapshot portfolio."""
        investment.current_manual_price = Decimal(str(new_price))
        investment.last_valuation_date = timezone.localdate()
        investment.save(update_fields=["current_manual_price", "last_valuation_date", "updated_at"])
        InvestmentService.record_snapshot(investment.user)
        return investment

    @staticmethod
    def record_snapshot(user) -> PortfolioValuationSnapshot:
        """Capture a snapshot of total cost basis vs manual valuation."""
        holdings = Investment.objects.filter(user=user)
        total_cost = sum((h.cost_basis for h in holdings), Decimal("0.00"))
        total_val = sum((h.current_value for h in holdings), Decimal("0.00"))
        return PortfolioValuationSnapshot.objects.create(
            user=user,
            snapshot_date=timezone.localdate(),
            total_cost_basis=quantize_money(total_cost),
            total_value=quantize_money(total_val),
        )

    @staticmethod
    def get_portfolio_summary(user) -> dict[str, Any]:
        """Compute portfolio totals, unrealized P&L, and asset class allocation."""
        holdings = list(Investment.objects.filter(user=user))
        total_cost = sum((h.cost_basis for h in holdings), Decimal("0.00"))
        total_value = sum((h.current_value for h in holdings), Decimal("0.00"))
        total_pnl = quantize_money(total_value - total_cost)
        return_pct = (
            quantize_money((total_pnl / total_cost) * Decimal("100.00"))
            if total_cost > Decimal("0.00")
            else Decimal("0.00")
        )

        allocation_map: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
        for h in holdings:
            allocation_map[h.get_asset_class_display()] += h.current_value

        allocation = [
            {
                "asset_class": k,
                "value": quantize_money(v),
                "percentage": (
                    float(quantize_money((v / total_value) * Decimal("100.00")))
                    if total_value > Decimal("0.00")
                    else 0.0
                ),
            }
            for k, v in allocation_map.items()
        ]
        allocation.sort(key=lambda x: x["value"], reverse=True)

        return {
            "holding_count": len(holdings),
            "total_cost_basis": quantize_money(total_cost),
            "total_value": quantize_money(total_value),
            "unrealized_pnl": total_pnl,
            "return_pct": return_pct,
            "allocation": allocation,
            "holdings": holdings,
        }
