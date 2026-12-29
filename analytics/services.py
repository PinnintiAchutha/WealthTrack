"""Pandas/NumPy analytics, spending patterns, and Financial Health Score engine."""

from datetime import date
from decimal import Decimal
from typing import Any

import numpy as np
import pandas as pd
from dateutil.relativedelta import relativedelta
from django.db.models import Sum
from django.utils import timezone

from accounts.services import AccountService
from budgets.services import BudgetService
from core.utils import (
    calculate_percentage_change,
    get_month_bounds,
    get_year_bounds,
    quantize_money,
)
from investments.services import InvestmentService
from loans.services import LoanService
from savings.services import SavingsService
from transactions.models import Transaction


class AnalyticsService:
    """Offline financial analytics powered by Pandas, NumPy, and rule-based scoring."""

    @staticmethod
    def build_dataframe(user, start_date: date | None = None, end_date: date | None = None) -> pd.DataFrame:
        """Load user transactions into a clean Pandas DataFrame."""
        qs = Transaction.objects.filter(user=user).select_related("income_category", "expense_category")
        if start_date:
            qs = qs.filter(transaction_date__gte=start_date)
        if end_date:
            qs = qs.filter(transaction_date__lte=end_date)

        rows = []
        for t in qs:
            rows.append(
                {
                    "date": pd.Timestamp(t.transaction_date),
                    "type": t.transaction_type,
                    "amount": float(t.amount),
                    "category": t.category_name,
                    "is_essential": bool(t.expense_category.is_essential) if t.expense_category else False,
                    "payment_method": t.payment_method,
                    "merchant": t.merchant or "Unknown",
                }
            )
        if not rows:
            return pd.DataFrame(
                columns=["date", "type", "amount", "category", "is_essential", "payment_method", "merchant"]
            )
        df = pd.DataFrame(rows)
        df["month"] = df["date"].dt.month
        df["weekday"] = df["date"].dt.day_name()
        return df

    @staticmethod
    def get_annual_analytics(user, year: int | None = None) -> dict[str, Any]:
        """Compute monthly income, expenses, savings, and savings rate for a year."""
        y = year or timezone.localdate().year
        start, end = get_year_bounds(y)
        df = AnalyticsService.build_dataframe(user, start_date=start, end_date=end)

        months = []
        total_inc = 0.0
        total_exp = 0.0
        for m in range(1, 13):
            m_df = df[df["month"] == m] if not df.empty else df
            inc = float(m_df[m_df["type"] == "income"]["amount"].sum()) if not m_df.empty else 0.0
            exp = float(m_df[m_df["type"] == "expense"]["amount"].sum()) if not m_df.empty else 0.0
            sav = inc - exp
            rate = round((sav / inc) * 100.0, 2) if inc > 0 else 0.0
            total_inc += inc
            total_exp += exp
            months.append(
                {
                    "month": m,
                    "label": date(y, m, 1).strftime("%b"),
                    "income": round(inc, 2),
                    "expenses": round(exp, 2),
                    "savings": round(sav, 2),
                    "savings_rate": rate,
                }
            )

        total_sav = total_inc - total_exp
        overall_rate = round((total_sav / total_inc) * 100.0, 2) if total_inc > 0 else 0.0
        return {
            "year": y,
            "total_income": round(total_inc, 2),
            "total_expenses": round(total_exp, 2),
            "total_savings": round(total_sav, 2),
            "savings_rate": overall_rate,
            "months": months,
        }

    @staticmethod
    def get_category_comparison(user) -> list[dict[str, Any]]:
        """Compare current month vs previous month spending per expense category."""
        today = timezone.localdate()
        cur_start, cur_end = get_month_bounds(today)
        prev_start, prev_end = get_month_bounds(today - relativedelta(months=1))

        cur_rows = {
            r["expense_category__name"] or "Uncategorized": Decimal(str(r["total"]))
            for r in Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.EXPENSE,
                transaction_date__gte=cur_start,
                transaction_date__lte=cur_end,
            )
            .values("expense_category__name")
            .annotate(total=Sum("amount"))
        }
        prev_rows = {
            r["expense_category__name"] or "Uncategorized": Decimal(str(r["total"]))
            for r in Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.EXPENSE,
                transaction_date__gte=prev_start,
                transaction_date__lte=prev_end,
            )
            .values("expense_category__name")
            .annotate(total=Sum("amount"))
        }

        all_cats = sorted(set(cur_rows.keys()) | set(prev_rows.keys()))
        comparison = []
        for cat in all_cats:
            cur_val = quantize_money(cur_rows.get(cat, Decimal("0.00")))
            prev_val = quantize_money(prev_rows.get(cat, Decimal("0.00")))
            delta_pct = calculate_percentage_change(cur_val, prev_val)
            comparison.append(
                {
                    "category": cat,
                    "current_month": cur_val,
                    "previous_month": prev_val,
                    "change_pct": delta_pct,
                }
            )
        comparison.sort(key=lambda x: x["current_month"], reverse=True)
        return comparison

    @staticmethod
    def get_spending_patterns(user) -> dict[str, Any]:
        """Analyze weekday spending, essential vs discretionary ratio, and NumPy stats."""
        df = AnalyticsService.build_dataframe(user)
        exp_df = df[df["type"] == "expense"] if not df.empty else df

        if exp_df.empty:
            return {
                "mean_expense": 0.0,
                "median_expense": 0.0,
                "std_expense": 0.0,
                "essential_total": 0.0,
                "discretionary_total": 0.0,
                "essential_pct": 0.0,
                "weekday_totals": {},
            }

        amounts = exp_df["amount"].to_numpy(dtype=float)
        essential_total = float(exp_df[exp_df["is_essential"]]["amount"].sum())
        discretionary_total = float(exp_df[~exp_df["is_essential"]]["amount"].sum())
        total = essential_total + discretionary_total

        weekday_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        grouped = exp_df.groupby("weekday")["amount"].sum().to_dict()
        weekday_totals = {day: round(float(grouped.get(day, 0.0)), 2) for day in weekday_order}

        return {
            "mean_expense": round(float(np.mean(amounts)), 2),
            "median_expense": round(float(np.median(amounts)), 2),
            "std_expense": round(float(np.std(amounts)), 2),
            "essential_total": round(essential_total, 2),
            "discretionary_total": round(discretionary_total, 2),
            "essential_pct": round((essential_total / total) * 100.0, 1) if total > 0 else 0.0,
            "weekday_totals": weekday_totals,
        }

    @staticmethod
    def calculate_financial_health_score(user) -> dict[str, Any]:
        """Compute a 0-100 Personal Financial Health Score with rule-based recommendations."""
        today = timezone.localdate()
        m_start, m_end = get_month_bounds(today)

        m_inc = (
            Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.INCOME,
                transaction_date__gte=m_start,
                transaction_date__lte=m_end,
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )
        m_exp = (
            Transaction.objects.filter(
                user=user,
                transaction_type=Transaction.TransactionType.EXPENSE,
                transaction_date__gte=m_start,
                transaction_date__lte=m_end,
            ).aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )

        # 1. Savings Rate (25 pts max; >=20% gets full 25)
        savings_rate = float(((m_inc - m_exp) / m_inc) * 100) if m_inc > 0 else 0.0
        savings_score = round(min(25.0, max(0.0, (savings_rate / 20.0) * 25.0)), 1)

        # 2. Emergency Fund Coverage (20 pts max; >=6 months gets full 20)
        ef_info = SavingsService.calculate_emergency_fund_target(user, months_coverage=6)
        ef_months = ef_info["current_coverage_months"]
        ef_score = round(min(20.0, max(0.0, (ef_months / 6.0) * 20.0)), 1)

        # 3. Budget Adherence (20 pts max)
        budget_report = BudgetService.get_budget_comparison_report(user)
        if budget_report["budget_count"] == 0:
            budget_score = 10.0
        else:
            healthy_ratio = (
                budget_report["budget_count"] - budget_report["overspent_count"]
            ) / budget_report["budget_count"]
            budget_score = round(healthy_ratio * 20.0, 1)

        # 4. Debt Manageability (20 pts max)
        debt_summary = LoanService.get_debt_summary(user)
        acc_summary = AccountService.get_account_summary(user)
        if debt_summary["total_outstanding"] == Decimal("0.00"):
            debt_score = 20.0
        elif acc_summary["total_assets"] > Decimal("0.00"):
            dti_ratio = float(debt_summary["total_outstanding"] / acc_summary["total_assets"])
            debt_score = round(max(0.0, 20.0 * (1.0 - min(dti_ratio, 1.0))), 1)
        else:
            debt_score = 5.0

        # 5. Investment Diversification (15 pts max; >=3 asset classes gets full 15)
        portfolio = InvestmentService.get_portfolio_summary(user)
        asset_classes_count = len(portfolio["allocation"])
        inv_score = round(min(15.0, (asset_classes_count / 3.0) * 15.0), 1)

        total_score = round(savings_score + ef_score + budget_score + debt_score + inv_score, 1)
        if total_score >= 80:
            grade = "Excellent"
        elif total_score >= 65:
            grade = "Good"
        elif total_score >= 45:
            grade = "Fair"
        else:
            grade = "Needs Attention"

        recommendations: list[str] = []
        if savings_rate < 20.0:
            recommendations.append("Aim to save at least 20% of your monthly income.")
        if ef_months < 6.0:
            recommendations.append("Build your emergency fund toward 6 months of average expenses.")
        if budget_report["overspent_count"] > 0:
            recommendations.append(f"Review {budget_report['overspent_count']} overspent budget(s) this month.")
        if asset_classes_count < 2:
            recommendations.append("Diversify investments across multiple asset classes (e.g., index funds, FD, gold).")
        if not recommendations:
            recommendations.append("Strong financial discipline! Keep maintaining your savings rate and portfolio balance.")

        return {
            "total_score": total_score,
            "grade": grade,
            "breakdown": {
                "savings_rate": {"score": savings_score, "max": 25},
                "emergency_fund": {"score": ef_score, "max": 20},
                "budget_adherence": {"score": budget_score, "max": 20},
                "debt_manageability": {"score": debt_score, "max": 20},
                "investment_diversification": {"score": inv_score, "max": 15},
            },
            "recommendations": recommendations,
        }
