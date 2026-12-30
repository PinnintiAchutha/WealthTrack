"""Web and REST API views for Budget Management."""

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from core.permissions import IsOwnerOrAdmin

from .forms import BudgetForm
from .models import Budget, BudgetAlert
from .rollover import BudgetRolloverService
from .rule_50_30_20 import Rule503020Analyzer
from .serializers import BudgetAlertSerializer, BudgetSerializer
from .services import BudgetService
from .zero_based import ZeroBasedBudgetAllocator


@login_required
def budget_list_view(request: HttpRequest) -> HttpResponse:
    """Budgets page with utilization charts, overspending alerts, and CRUD."""
    BudgetService.evaluate_budget_alerts(request.user)
    form = BudgetForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        budget = form.save(commit=False)
        budget.user = request.user
        budget.save()
        messages.success(request, f"Budget '{budget.name}' created.")
        return redirect("budgets:list")

    report = BudgetService.get_budget_comparison_report(request.user)
    alerts = BudgetAlert.objects.filter(user=request.user, is_acknowledged=False)[:10]

    labels = [item["budget"].name for item in report["items"]]
    limits = [float(item["limit_amount"]) for item in report["items"]]
    spent = [float(item["spent_amount"]) for item in report["items"]]

    return render(
        request,
        "budgets/budget_list.html",
        {
            "form": form,
            "report": report,
            "alerts": alerts,
            "chart_labels_json": json.dumps(labels),
            "chart_limits_json": json.dumps(limits),
            "chart_spent_json": json.dumps(spent),
        },
    )


@login_required
def budget_edit_view(request: HttpRequest, pk) -> HttpResponse:
    """Edit an existing budget."""
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    form = BudgetForm(request.user, request.POST or None, instance=budget)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Budget '{budget.name}' updated.")
        return redirect("budgets:list")
    return render(request, "budgets/budget_form.html", {"form": form, "budget": budget})


@login_required
def budget_delete_view(request: HttpRequest, pk) -> HttpResponse:
    """Soft-delete a budget."""
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    if request.method == "POST":
        budget.soft_delete()
        messages.info(request, f"Budget '{budget.name}' deleted.")
    return redirect("budgets:list")


@login_required
def acknowledge_budget_alert_view(request: HttpRequest, pk) -> HttpResponse:
    """Acknowledge a budget alert."""
    alert = get_object_or_404(BudgetAlert, pk=pk, user=request.user)
    if request.method == "POST":
        alert.is_acknowledged = True
        alert.save(update_fields=["is_acknowledged", "updated_at"])
    return redirect("budgets:list")


class BudgetViewSet(viewsets.ModelViewSet):
    """REST API ViewSet for Budgets."""

    serializer_class = BudgetSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        return Budget.objects.filter(user=self.request.user).select_related("category")

    def perform_create(self, serializer) -> None:
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance: Budget) -> None:
        instance.soft_delete()

    @action(detail=False, methods=["get"])
    def comparison(self, request: Request) -> Response:
        """Return budget vs actual comparison report."""
        report = BudgetService.get_budget_comparison_report(request.user)
        serialized_items = [
            {
                "budget_id": str(item["budget"].id),
                "budget_name": item["budget"].name,
                "limit_amount": str(item["limit_amount"]),
                "spent_amount": str(item["spent_amount"]),
                "remaining_amount": str(item["remaining_amount"]),
                "utilization_pct": str(item["utilization_pct"]),
                "status": item["status"],
            }
            for item in report["items"]
        ]
        return Response(
            {
                "budget_count": report["budget_count"],
                "total_limit": str(report["total_limit"]),
                "total_spent": str(report["total_spent"]),
                "total_remaining": str(report["total_remaining"]),
                "overspent_count": report["overspent_count"],
                "items": serialized_items,
            }
        )

    @action(detail=False, methods=["get"])
    def rule_50_30_20(self, request: Request) -> Response:
        """Analyze monthly cash flow against 50/30/20 Needs/Wants/Savings."""
        return Response(Rule503020Analyzer.analyze_month(request.user))

    @action(detail=True, methods=["get"])
    def rollover(self, request: Request, pk=None) -> Response:
        """Compute rollover carry-forward for a monthly budget."""
        budget = self.get_object()
        return Response(BudgetRolloverService.get_effective_budget_with_rollover(budget))

    @action(detail=False, methods=["post"])
    def zero_based(self, request: Request) -> Response:
        """Evaluate a zero-based budgeting allocation plan."""
        from decimal import Decimal

        income = Decimal(str(request.data.get("monthly_income", "0")))
        allocations = request.data.get("allocations", [])
        return Response(ZeroBasedBudgetAllocator.evaluate_plan(income, allocations))


class BudgetAlertViewSet(viewsets.ReadOnlyModelViewSet):
    """REST API ViewSet for BudgetAlerts."""

    serializer_class = BudgetAlertSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return BudgetAlert.objects.filter(user=self.request.user).select_related("budget")
