"""Web and REST API views for the main Financial Dashboard."""

import json
from datetime import date

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import DashboardService
from .waterfall import CashFlowWaterfallService


def _parse_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        return None


@login_required
def dashboard_view(request: HttpRequest) -> HttpResponse:
    """Main interactive financial dashboard."""
    start_date = _parse_date(request.GET.get("start_date"))
    end_date = _parse_date(request.GET.get("end_date"))
    data = DashboardService.get_dashboard_data(request.user, start_date=start_date, end_date=end_date)

    exp_labels = [e["expense_category__name"] or "Uncategorized" for e in data["expense_breakdown"]]
    exp_values = [float(e["total"]) for e in data["expense_breakdown"]]
    exp_colors = [e["expense_category__color"] or "#dc2626" for e in data["expense_breakdown"]]

    return render(
        request,
        "dashboard/index.html",
        {
            "data": data,
            "trend_labels_json": json.dumps(data["trend_labels"]),
            "trend_income_json": json.dumps(data["trend_income"]),
            "trend_expenses_json": json.dumps(data["trend_expenses"]),
            "exp_labels_json": json.dumps(exp_labels),
            "exp_values_json": json.dumps(exp_values),
            "exp_colors_json": json.dumps(exp_colors),
        },
    )


class DashboardSummaryAPIView(APIView):
    """REST API endpoint for dashboard KPIs and chart series."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        start_date = _parse_date(request.query_params.get("start_date"))
        end_date = _parse_date(request.query_params.get("end_date"))
        data = DashboardService.get_dashboard_data(request.user, start_date=start_date, end_date=end_date)
        return Response(
            {
                "period_start": data["period_start"].isoformat(),
                "period_end": data["period_end"].isoformat(),
                "total_balance": str(data["total_balance"]),
                "net_worth": str(data["net_worth"]),
                "total_income": str(data["total_income"]),
                "total_expenses": str(data["total_expenses"]),
                "monthly_savings": str(data["monthly_savings"]),
                "savings_rate": str(data["savings_rate"]),
                "budget_utilization_pct": str(data["budget_utilization_pct"]),
                "portfolio_value": str(data["portfolio_value"]),
                "total_debt": str(data["total_debt"]),
                "trend_labels": data["trend_labels"],
                "trend_income": data["trend_income"],
                "trend_expenses": data["trend_expenses"],
            }
        )


class CashFlowWaterfallAPIView(APIView):
    """REST API endpoint for monthly cash flow waterfall."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(CashFlowWaterfallService.get_monthly_waterfall(request.user))
