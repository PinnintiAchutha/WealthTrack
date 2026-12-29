"""Offline statistical spending anomaly detection using Z-score and IQR."""

from typing import Any

import numpy as np

from transactions.models import Transaction


class SpendingAnomalyDetector:
    """Detects unusual expense transactions using NumPy Z-score and IQR fences."""

    @staticmethod
    def detect_anomalies(
        user,
        z_threshold: float = 2.0,
        min_samples: int = 4,
    ) -> list[dict[str, Any]]:
        """Identify expense outliers relative to the user's historical spending."""
        expenses = list(
            Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.EXPENSE,
            )
            .select_related("expense_category")
            .order_by("-transaction_date")
        )
        if len(expenses) < min_samples:
            return []

        amounts = np.array([float(t.amount) for t in expenses], dtype=float)
        mean = float(np.mean(amounts))
        std = float(np.std(amounts))
        q1, q3 = np.percentile(amounts, [25, 75])
        iqr = float(q3 - q1)
        upper_iqr_fence = float(q3 + 1.5 * iqr)

        anomalies: list[dict[str, Any]] = []
        for t in expenses:
            amt = float(t.amount)
            z_score = ((amt - mean) / std) if std > 0 else 0.0
            is_z_outlier = z_score >= z_threshold
            is_iqr_outlier = iqr > 0 and amt > upper_iqr_fence

            if is_z_outlier or is_iqr_outlier:
                severity = "high" if z_score >= (z_threshold + 1.0) else "moderate"
                anomalies.append(
                    {
                        "transaction_id": str(t.id),
                        "title": t.title,
                        "category": t.category_name,
                        "date": t.transaction_date.isoformat(),
                        "amount": round(amt, 2),
                        "mean_expense": round(mean, 2),
                        "z_score": round(z_score, 2),
                        "severity": severity,
                    }
                )
        return anomalies
