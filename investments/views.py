"""Web and REST API views for Investment Portfolio Tracking."""

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from core.exceptions import WealthTrackError
from core.permissions import IsOwnerOrAdmin

from .analytics import InvestmentAnalyticsService
from .dividends import DividendTrackerService
from .forms import InvestmentForm, InvestmentTransactionForm
from .models import Investment, InvestmentTransaction
from .serializers import InvestmentSerializer, InvestmentTransactionSerializer
from .services import InvestmentService
from .tax_lots import FIFOTaxLotCalculator


@login_required
def investment_list_view(request: HttpRequest) -> HttpResponse:
    """Investments portfolio page with manual valuations, P&L, and allocation chart."""
    form = InvestmentForm(request.POST or None)
    txn_form = InvestmentTransactionForm(request.user, initial={"transaction_date": timezone.localdate()})

    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "create_investment" and form.is_valid():
            inv = form.save(commit=False)
            inv.user = request.user
            inv.save()
            InvestmentService.record_snapshot(request.user)
            messages.success(request, f"Investment '{inv.name}' added.")
            return redirect("investments:list")
        if action_type == "record_txn":
            txn_form = InvestmentTransactionForm(request.user, request.POST)
            if txn_form.is_valid():
                try:
                    InvestmentService.record_transaction(
                        user=request.user,
                        **txn_form.cleaned_data,
                    )
                    messages.success(request, "Investment transaction recorded.")
                    return redirect("investments:list")
                except WealthTrackError as exc:
                    messages.error(request, exc.message)

    summary = InvestmentService.get_portfolio_summary(request.user)
    recent_txns = InvestmentTransaction.objects.filter(user=request.user).select_related("investment")[:15]

    alloc_labels = [a["asset_class"] for a in summary["allocation"]]
    alloc_values = [float(a["value"]) for a in summary["allocation"]]

    return render(
        request,
        "investments/investment_list.html",
        {
            "form": form,
            "txn_form": txn_form,
            "summary": summary,
            "recent_txns": recent_txns,
            "alloc_labels_json": json.dumps(alloc_labels),
            "alloc_values_json": json.dumps(alloc_values),
        },
    )


@login_required
def investment_edit_view(request: HttpRequest, pk) -> HttpResponse:
    """Edit an existing investment holding or update its manual valuation."""
    inv = get_object_or_404(Investment, pk=pk, user=request.user)
    form = InvestmentForm(request.POST or None, instance=inv)
    if request.method == "POST" and form.is_valid():
        updated = form.save(commit=False)
        updated.last_valuation_date = timezone.localdate()
        updated.save()
        InvestmentService.record_snapshot(request.user)
        messages.success(request, f"Investment '{inv.name}' updated.")
        return redirect("investments:list")
    return render(request, "investments/investment_form.html", {"form": form, "investment": inv})


@login_required
def investment_delete_view(request: HttpRequest, pk) -> HttpResponse:
    """Soft-delete an investment holding."""
    inv = get_object_or_404(Investment, pk=pk, user=request.user)
    if request.method == "POST":
        inv.soft_delete()
        messages.info(request, f"Investment '{inv.name}' deleted.")
    return redirect("investments:list")


class InvestmentViewSet(viewsets.ModelViewSet):
    """REST API ViewSet for Investments."""

    serializer_class = InvestmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        return Investment.objects.filter(user=self.request.user)

    def perform_create(self, serializer) -> None:
        serializer.save(user=self.request.user)
        InvestmentService.record_snapshot(self.request.user)

    def perform_destroy(self, instance: Investment) -> None:
        instance.soft_delete()

    @action(detail=False, methods=["get"])
    def summary(self, request: Request) -> Response:
        """Return portfolio summary and asset allocation."""
        data = InvestmentService.get_portfolio_summary(request.user)
        return Response(
            {
                "holding_count": data["holding_count"],
                "total_cost_basis": str(data["total_cost_basis"]),
                "total_value": str(data["total_value"]),
                "unrealized_pnl": str(data["unrealized_pnl"]),
                "return_pct": str(data["return_pct"]),
                "allocation": data["allocation"],
            }
        )

    @action(detail=True, methods=["post"])
    def record_transaction(self, request: Request, pk=None) -> Response:
        """Record a buy/sell/dividend/interest transaction for an investment."""
        inv = self.get_object()
        serializer = InvestmentTransactionSerializer(data={**request.data, "investment": inv.id})
        serializer.is_valid(raise_exception=True)
        txn = InvestmentService.record_transaction(
            user=request.user,
            investment=inv,
            action_type=serializer.validated_data["action_type"],
            quantity=serializer.validated_data["quantity"],
            price_per_unit=serializer.validated_data["price_per_unit"],
            fees=serializer.validated_data.get("fees", 0),
            transaction_date=serializer.validated_data.get("transaction_date"),
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(InvestmentTransactionSerializer(txn).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def dividends(self, request: Request) -> Response:
        """Return dividend and interest income summary with yield-on-cost."""
        return Response(DividendTrackerService.get_income_summary(request.user))

    @action(detail=True, methods=["get"])
    def realized_gains(self, request: Request, pk=None) -> Response:
        """Compute FIFO realized capital gains for an investment holding."""
        inv = self.get_object()
        return Response(FIFOTaxLotCalculator.calculate_realized_gains(inv))

    @action(detail=False, methods=["post"])
    def rebalance(self, request: Request) -> Response:
        """Compute target asset-class rebalancing actions."""
        from decimal import Decimal

        targets = {k: Decimal(str(v)) for k, v in request.data.get("target_weights", {}).items()}
        return Response(InvestmentAnalyticsService.compute_rebalancing_plan(request.user, targets))
