"""Income stability, diversification (HHI), and growth analytics."""

from decimal import Decimal
from typing import Any

from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
import numpy as np

from core.utils import calculate_percentage_change, get_year_bounds, quantize_money
from transactions.models import Transaction


class IncomeAnalyticsService:
    """Computes income stability, stream diversification, and YoY growth."""

    @staticmethod
    def analyze_stability(user, year: int | None = None) -> dict[str, Any]:
        """Compute monthly income mean, std dev, coefficient of variation, and stability score."""
        y = year or timezone.localdate().year
        start, end = get_year_bounds(y)
        rows = list(
            Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.INCOME,
                transaction_date__gte=start,
                transaction_date__lte=end,
            )
            .annotate(m=TruncMonth("transaction_date"))
            .values("m")
            .annotate(total=Sum("amount"))
        )
        if not rows:
            return {"year": y, "active_months": 0, "mean_monthly": 0.0, "cv": 0.0, "stability_score": 0.0}

        vals = np.array([float(r["total"]) for r in rows], dtype=float)
        mean_v = float(np.mean(vals))
        std_v = float(np.std(vals))
        cv = (std_v / mean_v) if mean_v > 0 else 0.0
        stability_score = round(max(0.0, min(100.0, (1.0 - cv) * 100.0)), 1)

        return {
            "year": y,
            "active_months": len(vals),
            "mean_monthly": round(mean_v, 2),
            "std_monthly": round(std_v, 2),
            "cv": round(cv, 3),
            "stability_score": stability_score,
        }

    @staticmethod
    def analyze_diversification(user, year: int | None = None) -> dict[str, Any]:
        """Compute Herfindahl-Hirschman Index (HHI) across income streams."""
        y = year or timezone.localdate().year
        start, end = get_year_bounds(y)
        streams = list(
            Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.INCOME,
                transaction_date__gte=start,
                transaction_date__lte=end,
            )
            .values("income_category__name")
            .annotate(total=Sum("amount"))
        )
        total = sum((Decimal(str(s["total"])) for s in streams), Decimal("0.00"))
        if total <= Decimal("0.00"):
            return {"stream_count": 0, "hhi": 0.0, "diversification_label": "No Income"}

        hhi = sum((float(Decimal(str(s["total"])) / total) ** 2 for s in streams))
        label = "Highly Diversified" if hhi < 0.4 else ("Moderately Diversified" if hhi < 0.7 else "Concentrated")
        return {"stream_count": len(streams), "hhi": round(hhi, 3), "diversification_label": label}

    @staticmethod
    def calculate_yoy_growth(user, year: int | None = None) -> dict[str, Any]:
        """Compare total income in `year` vs `year - 1`."""
        y = year or timezone.localdate().year
        cur_s, cur_e = get_year_bounds(y)
        prev_s, prev_e = get_year_bounds(y - 1)
        cur = quantize_money(
            Transaction.objects.filter(
                user=user, transaction_type=Transaction.TransactionType.INCOME,
                transaction_date__gte=cur_s, transaction_date__lte=cur_e,
            ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        )
        prev = quantize_money(
            Transaction.objects.filter(
                user=user, transaction_type=Transaction.TransactionType.INCOME,
                transaction_date__gte=prev_s, transaction_date__lte=prev_e,
            ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        )
        return {"year": y, "current_income": cur, "previous_income": prev, "yoy_growth_pct": calculate_percentage_change(cur, prev)}
