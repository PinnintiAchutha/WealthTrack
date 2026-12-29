"""Credit card utilization analytics and optimal paydown recommendations."""

from decimal import Decimal
from typing import Any

from accounts.models import Account
from core.utils import quantize_money


class CreditUtilizationService:
    """Computes credit card utilization ratios and target paydown amounts."""

    @staticmethod
    def analyze_card(account: Account) -> dict[str, Any]:
        """Analyze utilization for a single credit card account."""
        used = abs(account.balance) if account.balance < Decimal("0.00") else Decimal("0.00")
        limit = account.credit_limit
        util_pct = (
            quantize_money((used / limit) * Decimal("100.00"))
            if limit > Decimal("0.00")
            else Decimal("0.00")
        )
        pay_to_30 = max(Decimal("0.00"), quantize_money(used - (limit * Decimal("0.30"))))
        pay_to_10 = max(Decimal("0.00"), quantize_money(used - (limit * Decimal("0.10"))))

        if util_pct <= Decimal("10.00"):
            band = "optimal"
        elif util_pct <= Decimal("30.00"):
            band = "good"
        elif util_pct <= Decimal("50.00"):
            band = "elevated"
        else:
            band = "high_risk"

        return {
            "account_id": str(account.id),
            "name": account.name,
            "credit_limit": limit,
            "balance_used": quantize_money(used),
            "available_credit": max(Decimal("0.00"), quantize_money(limit - used)),
            "utilization_pct": util_pct,
            "band": band,
            "paydown_to_30_pct": pay_to_30,
            "paydown_to_10_pct": pay_to_10,
        }

    @staticmethod
    def get_user_credit_summary(user) -> dict[str, Any]:
        """Compute aggregate credit utilization across all active credit card accounts."""
        cards = Account.objects.filter(
            user=user,
            account_type=Account.AccountType.CREDIT_CARD,
            is_active=True,
        )
        items = [CreditUtilizationService.analyze_card(c) for c in cards]
        total_limit = sum((i["credit_limit"] for i in items), Decimal("0.00"))
        total_used = sum((i["balance_used"] for i in items), Decimal("0.00"))
        agg_util = (
            quantize_money((total_used / total_limit) * Decimal("100.00"))
            if total_limit > Decimal("0.00")
            else Decimal("0.00")
        )
        return {
            "card_count": len(items),
            "total_limit": quantize_money(total_limit),
            "total_used": quantize_money(total_used),
            "aggregate_utilization_pct": agg_util,
            "cards": items,
        }
