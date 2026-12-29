"""Duplicate transaction detection service for WealthTrack."""

from datetime import timedelta
from decimal import Decimal
from typing import Any

from transactions.models import Transaction


class TransactionDeduplicationService:
    """Identifies potential duplicate transactions within a configurable date window."""

    @staticmethod
    def _token_similarity(a: str, b: str) -> float:
        tokens_a = {t for t in a.lower().split() if len(t) > 1}
        tokens_b = {t for t in b.lower().split() if len(t) > 1}
        if not tokens_a or not tokens_b:
            return 1.0 if a.strip().lower() == b.strip().lower() else 0.0
        intersection = len(tokens_a & tokens_b)
        union = len(tokens_a | tokens_b)
        return intersection / union if union > 0 else 0.0

    @classmethod
    def find_potential_duplicates(
        cls,
        user,
        date_window_days: int = 2,
        min_similarity: float = 0.5,
    ) -> list[dict[str, Any]]:
        """Scan user's transactions and return suspected duplicate pairs."""
        txns = list(
            Transaction.objects.filter(user=user)
            .select_related("account")
            .order_by("transaction_date", "created_at")
        )
        duplicates: list[dict[str, Any]] = []
        n = len(txns)

        for i in range(n):
            t1 = txns[i]
            for j in range(i + 1, n):
                t2 = txns[j]
                if (t2.transaction_date - t1.transaction_date).days > date_window_days:
                    break
                if t1.transaction_type != t2.transaction_type:
                    continue
                if t1.amount != t2.amount:
                    continue
                sim = cls._token_similarity(f"{t1.title} {t1.merchant}", f"{t2.title} {t2.merchant}")
                if sim >= min_similarity:
                    duplicates.append(
                        {
                            "first_id": str(t1.id),
                            "second_id": str(t2.id),
                            "amount": str(t1.amount),
                            "first_date": t1.transaction_date.isoformat(),
                            "second_date": t2.transaction_date.isoformat(),
                            "title": t1.title,
                            "similarity": round(sim, 2),
                        }
                    )
        return duplicates
