"""Web and REST API views for Savings Management."""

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

from core.permissions import IsOwnerOrAdmin

from .forms import SavingsContributionForm, SavingsGoalForm
from .models import SavingsContribution, SavingsGoal
from .optimizer import SavingsOptimizerService
from .serializers import SavingsContributionSerializer, SavingsGoalSerializer
from .services import SavingsService


@login_required
def savings_list_view(request: HttpRequest) -> HttpResponse:
    """Savings goals, emergency fund planner, and contribution tracking page."""
    form = SavingsGoalForm(request.user, request.POST or None)
    contrib_form = SavingsContributionForm(request.user, initial={"contribution_date": timezone.localdate()})

    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "create_goal" and form.is_valid():
            goal = form.save(commit=False)
            goal.user = request.user
            goal.save()
            messages.success(request, f"Savings goal '{goal.name}' created.")
            return redirect("savings:list")
        if action_type == "add_contribution":
            contrib_form = SavingsContributionForm(request.user, request.POST)
            if contrib_form.is_valid():
                SavingsService.add_contribution(
                    user=request.user,
                    goal=contrib_form.cleaned_data["goal"],
                    amount=contrib_form.cleaned_data["amount"],
                    contribution_date=contrib_form.cleaned_data["contribution_date"],
                    notes=contrib_form.cleaned_data.get("notes", ""),
                )
                messages.success(request, "Contribution recorded successfully.")
                return redirect("savings:list")

    summary = SavingsService.get_savings_summary(request.user)
    emergency_fund = SavingsService.calculate_emergency_fund_target(request.user)
    recent_contributions = SavingsContribution.objects.filter(user=request.user).select_related("goal")[:15]

    goal_labels = [g.name for g in summary["goals"]]
    goal_saved = [float(g.current_amount) for g in summary["goals"]]
    goal_targets = [float(g.target_amount) for g in summary["goals"]]

    return render(
        request,
        "savings/savings_list.html",
        {
            "form": form,
            "contrib_form": contrib_form,
            "summary": summary,
            "emergency_fund": emergency_fund,
            "recent_contributions": recent_contributions,
            "chart_labels_json": json.dumps(goal_labels),
            "chart_saved_json": json.dumps(goal_saved),
            "chart_targets_json": json.dumps(goal_targets),
        },
    )


@login_required
def savings_edit_view(request: HttpRequest, pk) -> HttpResponse:
    """Edit an existing savings goal."""
    goal = get_object_or_404(SavingsGoal, pk=pk, user=request.user)
    form = SavingsGoalForm(request.user, request.POST or None, instance=goal)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Savings goal '{goal.name}' updated.")
        return redirect("savings:list")
    return render(request, "savings/savings_form.html", {"form": form, "goal": goal})


@login_required
def savings_delete_view(request: HttpRequest, pk) -> HttpResponse:
    """Soft-delete a savings goal."""
    goal = get_object_or_404(SavingsGoal, pk=pk, user=request.user)
    if request.method == "POST":
        goal.soft_delete()
        messages.info(request, f"Savings goal '{goal.name}' deleted.")
    return redirect("savings:list")


class SavingsGoalViewSet(viewsets.ModelViewSet):
    """REST API ViewSet for SavingsGoals."""

    serializer_class = SavingsGoalSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        return SavingsGoal.objects.filter(user=self.request.user)

    def perform_create(self, serializer) -> None:
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance: SavingsGoal) -> None:
        instance.soft_delete()

    @action(detail=True, methods=["post"])
    def contribute(self, request: Request, pk=None) -> Response:
        """Add a contribution to a specific savings goal."""
        goal = self.get_object()
        serializer = SavingsContributionSerializer(data={**request.data, "goal": goal.id})
        serializer.is_valid(raise_exception=True)
        contrib = SavingsService.add_contribution(
            user=request.user,
            goal=goal,
            amount=serializer.validated_data["amount"],
            contribution_date=serializer.validated_data.get("contribution_date"),
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(SavingsContributionSerializer(contrib).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def emergency_fund(self, request: Request) -> Response:
        """Return emergency fund recommendation."""
        months = int(request.query_params.get("months", 6))
        return Response(SavingsService.calculate_emergency_fund_target(request.user, months_coverage=months))

    @action(detail=False, methods=["post"])
    def allocate_surplus(self, request: Request) -> Response:
        """Recommend priority-weighted monthly surplus allocation across goals."""
        from decimal import Decimal

        surplus = Decimal(str(request.data.get("monthly_surplus", "0")))
        return Response({"allocations": SavingsOptimizerService.allocate_monthly_surplus(request.user, surplus)})

    @action(detail=False, methods=["get"])
    def roundup_simulation(self, request: Request) -> Response:
        """Simulate spare-change round-up savings from historical expenses."""
        step = int(request.query_params.get("round_to", 5))
        return Response(SavingsOptimizerService.simulate_roundup_savings(request.user, round_to=step))
