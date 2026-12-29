"""Web and REST API views for Financial Forecasting."""

import json

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import ForecastingService


@login_required
def forecasting_view(request: HttpRequest) -> HttpResponse:
    """Offline financial forecasting page."""
    horizon = int(request.GET.get("horizon", 6))
    result = ForecastingService.generate_forecast(request.user, horizon_months=horizon)

    hist_labels = [h["label"] for h in result["history"]]
    fut_labels = [f["label"] for f in result["forecast"]]
    all_labels = hist_labels + fut_labels

    hist_exp = [h["expenses"] for h in result["history"]] + [None] * len(fut_labels)
    fut_exp = [None] * len(hist_labels) + [f["estimated_expenses"] for f in result["forecast"]]
    fut_sav = [None] * len(hist_labels) + [f["estimated_savings"] for f in result["forecast"]]

    return render(
        request,
        "forecasting/forecast.html",
        {
            "result": result,
            "horizon": horizon,
            "all_labels_json": json.dumps(all_labels),
            "hist_exp_json": json.dumps(hist_exp),
            "fut_exp_json": json.dumps(fut_exp),
            "fut_sav_json": json.dumps(fut_sav),
        },
    )


class ForecastAPIView(APIView):
    """REST API endpoint for offline financial forecasts (labeled as estimates)."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        horizon = int(request.query_params.get("horizon", 6))
        return Response(ForecastingService.generate_forecast(request.user, horizon_months=horizon))
