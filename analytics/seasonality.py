"""12-month seasonal spending index and peak-month detector."""

from datetime import date
from typing import Any

import numpy as np
from django.db.models import Sum
from django.db.models.functions import ExtractMonth

from transactions.models import Transaction


class SeasonalityAnalyzer:
    """Computes normalized 12-month seasonal spending indices."""

    @staticmethod
    def compute_seasonal_index(user, year: int | None = None) -> dict[str, Any]:
        """Return monthly seasonal index (1.0 = average month) for expense patterns."""
        qs = Transaction.objects.filter(
            user=user,
            transaction_type=Transaction.TransactionType.EXPENSE,
        )
        if year:
            qs = qs.filter(transaction_date__year=year)

        rows = list(
            qs.annotate(m=ExtractMonth("transaction_date"))
            .values("m")
            .annotate(total=Sum("amount"))
        )
        month_totals = {r["m"]: float(r["total"]) for r in rows}
        values = [month_totals.get(m, 0.0) for m in range(1, 13)]
        non_zero = [v for v in values if v > 0]
        mean_val = float(np.mean(non_zero)) if non_zero else 0.0

        monthly_indices = []
        for m in range(1, 13):
            val = values[m - 1]
            idx = round(val / mean_val, 2) if mean_val > 0 else 0.0
            monthly_indices.append(
                {
                    "month": m,
                    "label": date(2026, m, 1).strftime("%b"),
                    "spend": round(val, 2),
                    "seasonal_index": idx,
                }
            )

        peak = max(monthly_indices, key=lambda x: x["seasonal_index"])
        return {
            "average_active_month_spend": round(mean_val, 2),
            "peak_month": peak["label"] if peak["spend"] > 0 else None,
            "peak_index": peak["seasonal_index"],
            "months": monthly_indices,
        }
