"""Merchant concentration, frequency, and spending drift analytics."""

from decimal import Decimal
from typing import Any

from django.db.models import Avg, Count, Sum

from core.utils import quantize_money
from transactions.models import Transaction


class MerchantAnalyticsService:
    """Analyzes repeat merchants, concentration risk, and average ticket size."""

    @staticmethod
    def get_merchant_insights(user, top_n: int = 10) -> dict[str, Any]:
        """Return top merchants by spend, frequency, and concentration share."""
        qs = Transaction.objects.filter(
            user=user,
            transaction_type=Transaction.TransactionType.EXPENSE,
        ).exclude(merchant="")

        total_merchant_spend = quantize_money(
            qs.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        )
        rows = list(
            qs.values("merchant")
            .annotate(
                total_spend=Sum("amount"),
                tx_count=Count("id"),
                avg_ticket=Avg("amount"),
            )
            .order_by("-total_spend")[:top_n]
        )

        merchants: list[dict[str, Any]] = []
        for r in rows:
            spend = quantize_money(r["total_spend"])
            share_pct = (
                quantize_money((spend / total_merchant_spend) * Decimal("100.00"))
                if total_merchant_spend > Decimal("0.00")
                else Decimal("0.00")
            )
            merchants.append(
                {
                    "merchant": r["merchant"],
                    "total_spend": spend,
                    "transaction_count": r["tx_count"],
                    "avg_ticket": quantize_money(r["avg_ticket"]),
                    "share_pct": share_pct,
                }
            )

        return {
            "total_merchant_spend": total_merchant_spend,
            "unique_merchants": qs.values("merchant").distinct().count(),
            "top_merchants": merchants,
        }
