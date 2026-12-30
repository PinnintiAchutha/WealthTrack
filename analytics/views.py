"""Web and REST API views for Financial Analytics."""

import json

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .anomalies import SpendingAnomalyDetector
from .merchant_analytics import MerchantAnalyticsService
from .seasonality import SeasonalityAnalyzer
from .services import AnalyticsService


@login_required
def analytics_view(request: HttpRequest) -> HttpResponse:
    """Financial analytics page with annual trends, category comparison, and Health Score."""
    year = int(request.GET.get("year", timezone.localdate().year))
    annual = AnalyticsService.get_annual_analytics(request.user, year=year)
    category_comparison = AnalyticsService.get_category_comparison(request.user)
    patterns = AnalyticsService.get_spending_patterns(request.user)
    health_score = AnalyticsService.calculate_financial_health_score(request.user)

    return render(
        request,
        "analytics/analytics.html",
        {
            "year": year,
            "annual": annual,
            "category_comparison": category_comparison,
            "patterns": patterns,
            "health_score": health_score,
            "month_labels_json": json.dumps([m["label"] for m in annual["months"]]),
            "month_income_json": json.dumps([m["income"] for m in annual["months"]]),
            "month_expenses_json": json.dumps([m["expenses"] for m in annual["months"]]),
            "month_savings_json": json.dumps([m["savings"] for m in annual["months"]]),
            "weekday_labels_json": json.dumps(list(patterns["weekday_totals"].keys())),
            "weekday_values_json": json.dumps(list(patterns["weekday_totals"].values())),
        },
    )


class AnalyticsAPIView(APIView):
    """REST API endpoint returning annual analytics, patterns, and financial health score."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        year = int(request.query_params.get("year", timezone.localdate().year))
        return Response(
            {
                "annual": AnalyticsService.get_annual_analytics(request.user, year=year),
                "spending_patterns": AnalyticsService.get_spending_patterns(request.user),
                "health_score": AnalyticsService.calculate_financial_health_score(request.user),
            }
        )


class AnomaliesAPIView(APIView):
    """REST API endpoint for statistical spending anomaly detection."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        z = float(request.query_params.get("z_threshold", 2.0))
        return Response({"anomalies": SpendingAnomalyDetector.detect_anomalies(request.user, z_threshold=z)})


class MerchantInsightsAPIView(APIView):
    """REST API endpoint for merchant concentration analytics."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(MerchantAnalyticsService.get_merchant_insights(request.user))


class SeasonalityAPIView(APIView):
    """REST API endpoint for 12-month seasonal spending index."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        year = request.query_params.get("year")
        return Response(SeasonalityAnalyzer.compute_seasonal_index(request.user, year=int(year) if year else None))
