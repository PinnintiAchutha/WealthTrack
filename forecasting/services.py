"""Offline forecasting service using moving averages, linear regression, and Scikit-learn."""

from datetime import date
from decimal import Decimal
import math
from typing import Any

from dateutil.relativedelta import relativedelta
from django.db.models import Sum
from django.utils import timezone
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge

from core.utils import get_month_bounds
from transactions.models import Transaction

ESTIMATE_DISCLAIMER = (
    "ESTIMATE ONLY: Generated locally from your historical records using statistical and "
    "Scikit-learn regression models. Actual future amounts may vary."
)


class ForecastingService:
    """Offline financial forecasting for expenses, savings, and budget requirements."""

    @staticmethod
    def get_historical_monthly_series(user, months_back: int = 12) -> list[dict[str, Any]]:
        """Collect monthly income, expenses, and net savings for the past N months."""
        today = timezone.localdate()
        series: list[dict[str, Any]] = []
        for offset in range(months_back - 1, -1, -1):
            ref = today - relativedelta(months=offset)
            start, end = get_month_bounds(ref)
            qs = Transaction.objects.filter(
                user=user,
                transaction_date__gte=start,
                transaction_date__lte=end,
            )
            inc = float(
                qs.filter(transaction_type=Transaction.TransactionType.INCOME).aggregate(total=Sum("amount"))["total"]
                or Decimal("0.00")
            )
            exp = float(
                qs.filter(transaction_type=Transaction.TransactionType.EXPENSE).aggregate(total=Sum("amount"))["total"]
                or Decimal("0.00")
            )
            series.append(
                {
                    "year": ref.year,
                    "month": ref.month,
                    "label": ref.strftime("%b %Y"),
                    "income": round(inc, 2),
                    "expenses": round(exp, 2),
                    "savings": round(inc - exp, 2),
                }
            )
        return series

    @staticmethod
    def moving_average_forecast(values: list[float], window: int = 3, horizon: int = 6) -> list[float]:
        """Compute rolling moving average projection."""
        if not values:
            return [0.0] * horizon
        buf = list(values)
        preds: list[float] = []
        for _ in range(horizon):
            tail = buf[-min(window, len(buf)):]
            nxt = max(0.0, round(float(np.mean(tail)), 2))
            preds.append(nxt)
            buf.append(nxt)
        return preds

    @staticmethod
    def linear_regression_forecast(values: list[float], horizon: int = 6) -> list[float]:
        """Fit an ordinary least-squares Scikit-learn LinearRegression model."""
        if len(values) < 2 or all(v == 0.0 for v in values):
            return [round(float(np.mean(values)), 2) if values else 0.0] * horizon

        x = np.arange(len(values)).reshape(-1, 1)
        y = np.array(values, dtype=float)
        model = LinearRegression()
        model.fit(x, y)

        future_x = np.arange(len(values), len(values) + horizon).reshape(-1, 1)
        preds = model.predict(future_x)
        return [max(0.0, round(float(p), 2)) for p in preds]

    @staticmethod
    def ridge_seasonal_forecast(
        values: list[float],
        months: list[int],
        horizon: int = 6,
    ) -> list[float]:
        """Fit a Scikit-learn Ridge regression with trend and cyclic month features."""
        if len(values) < 3 or all(v == 0.0 for v in values):
            return ForecastingService.moving_average_forecast(values, window=3, horizon=horizon)

        def _features(idx: int, m: int) -> list[float]:
            angle = 2.0 * math.pi * (m / 12.0)
            return [float(idx), math.sin(angle), math.cos(angle)]

        x = np.array([_features(i, m) for i, m in enumerate(months)], dtype=float)
        y = np.array(values, dtype=float)
        model = Ridge(alpha=1.0)
        model.fit(x, y)

        last_month = months[-1]
        future_features = []
        for h in range(1, horizon + 1):
            fut_m = ((last_month - 1 + h) % 12) + 1
            future_features.append(_features(len(values) - 1 + h, fut_m))
        preds = model.predict(np.array(future_features, dtype=float))
        return [max(0.0, round(float(p), 2)) for p in preds]

    @staticmethod
    def generate_forecast(user, horizon_months: int = 6, months_back: int = 12) -> dict[str, Any]:
        """Generate multi-model offline financial forecast clearly labeled as estimates."""
        horizon = max(1, min(24, horizon_months))
        history = ForecastingService.get_historical_monthly_series(user, months_back=months_back)
        exp_vals = [row["expenses"] for row in history]
        inc_vals = [row["income"] for row in history]
        months_num = [row["month"] for row in history]

        exp_ma = ForecastingService.moving_average_forecast(exp_vals, window=3, horizon=horizon)
        exp_lr = ForecastingService.linear_regression_forecast(exp_vals, horizon=horizon)
        exp_ridge = ForecastingService.ridge_seasonal_forecast(exp_vals, months_num, horizon=horizon)
        inc_lr = ForecastingService.linear_regression_forecast(inc_vals, horizon=horizon)

        exp_std = float(np.std(exp_vals)) if exp_vals else 0.0
        today = timezone.localdate()

        forecast_rows: list[dict[str, Any]] = []
        for idx in range(horizon):
            fut_date = today + relativedelta(months=idx + 1)
            blended_exp = round((exp_ma[idx] + exp_lr[idx] + exp_ridge[idx]) / 3.0, 2)
            est_inc = inc_lr[idx]
            est_sav = round(est_inc - blended_exp, 2)
            recommended_budget = round(blended_exp * 1.05, 2)  # 5% safety buffer
            forecast_rows.append(
                {
                    "label": fut_date.strftime("%b %Y"),
                    "estimated_income": est_inc,
                    "estimated_expenses": blended_exp,
                    "moving_avg_expense": exp_ma[idx],
                    "linear_reg_expense": exp_lr[idx],
                    "ridge_seasonal_expense": exp_ridge[idx],
                    "estimated_savings": est_sav,
                    "recommended_budget": recommended_budget,
                    "lower_bound": max(0.0, round(blended_exp - exp_std, 2)),
                    "upper_bound": round(blended_exp + exp_std, 2),
                    "is_estimate": True,
                }
            )

        return {
            "is_estimate": True,
            "disclaimer": ESTIMATE_DISCLAIMER,
            "horizon_months": horizon,
            "history": history,
            "forecast": forecast_rows,
            "avg_historical_expense": round(float(np.mean(exp_vals)) if exp_vals else 0.0, 2),
            "avg_historical_income": round(float(np.mean(inc_vals)) if inc_vals else 0.0, 2),
        }
