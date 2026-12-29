"""Custom Report Builder query and aggregation engine."""

from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Avg, Count, Max, Min, Sum

from core.utils import quantize_money
from transactions.models import Transaction


class CustomReportBuilder:
    """Executes user-defined grouping, filtering, and aggregation queries on transactions."""

    VALID_GROUP_BY = {
        "transaction_type": "transaction_type",
        "account": "account__name",
        "payment_method": "payment_method",
        "merchant": "merchant",
        "month": "transaction_date__month",
        "year": "transaction_date__year",
    }

    @classmethod
    def build_report(
        cls,
        user,
        group_by: str = "payment_method",
        transaction_type: str | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        min_amount: Decimal | None = None,
        order_desc: bool = True,
    ) -> dict[str, Any]:
        """Run a grouped aggregation query and return structured report rows."""
        group_field = cls.VALID_GROUP_BY.get(group_by, "payment_method")
        qs = Transaction.objects.filter(user=user)

        if transaction_type in {Transaction.TransactionType.INCOME, Transaction.TransactionType.EXPENSE}:
            qs = qs.filter(transaction_type=transaction_type)
        if start_date:
            qs = qs.filter(transaction_date__gte=start_date)
        if end_date:
            qs = qs.filter(transaction_date__lte=end_date)
        if min_amount is not None:
            qs = qs.filter(amount__gte=min_amount)

        order_expr = "-total_amount" if order_desc else "total_amount"
        rows_qs = (
            qs.values(group_field)
            .annotate(
                total_amount=Sum("amount"),
                avg_amount=Avg("amount"),
                min_amount=Min("amount"),
                max_amount=Max("amount"),
                tx_count=Count("id"),
            )
            .order_by(order_expr)
        )

        rows: list[dict[str, Any]] = []
        grand_total = Decimal("0.00")
        for r in rows_qs:
            total = quantize_money(r["total_amount"] or Decimal("0.00"))
            grand_total += total
            rows.append(
                {
                    "group": r[group_field] or "Unspecified",
                    "count": r["tx_count"],
                    "total_amount": total,
                    "avg_amount": quantize_money(r["avg_amount"] or Decimal("0.00")),
                    "min_amount": quantize_money(r["min_amount"] or Decimal("0.00")),
                    "max_amount": quantize_money(r["max_amount"] or Decimal("0.00")),
                }
            )

        return {
            "group_by": group_by,
            "row_count": len(rows),
            "grand_total": quantize_money(grand_total),
            "rows": rows,
        }
