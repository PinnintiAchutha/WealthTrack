"""Web and REST API views for Recurring Transactions."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from core.permissions import IsOwnerOrAdmin

from .forms import RecurringTransactionForm
from .models import RecurringTransaction
from .serializers import RecurringTransactionSerializer
from .services import RecurringService


@login_required
def recurring_list_view(request: HttpRequest) -> HttpResponse:
    """Recurring transactions and subscription management page."""
    form = RecurringTransactionForm(request.user, request.POST or None)
    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "execute_due":
            count = RecurringService.execute_due_transactions(user=request.user)
            messages.success(request, f"Executed {count} due recurring transaction(s).")
            return redirect("recurring:list")
        if form.is_valid():
            item = form.save(commit=False)
            item.user = request.user
            item.save()
            messages.success(request, f"Recurring schedule '{item.title}' created.")
            return redirect("recurring:list")

    items = RecurringTransaction.objects.filter(user=request.user).select_related("account")
    upcoming = RecurringService.get_upcoming_payments(request.user, days_ahead=30)
    sub_summary = RecurringService.get_subscription_summary(request.user)

    return render(
        request,
        "recurring/recurring_list.html",
        {
            "form": form,
            "items": items,
            "upcoming": upcoming,
            "sub_summary": sub_summary,
        },
    )


@login_required
def recurring_execute_now_view(request: HttpRequest, pk) -> HttpResponse:
    """Manually trigger execution of a recurring transaction."""
    item = get_object_or_404(RecurringTransaction, pk=pk, user=request.user)
    if request.method == "POST":
        RecurringService.execute_recurring_item(item)
        messages.success(request, f"Executed '{item.title}' and updated next run date.")
    return redirect("recurring:list")


@login_required
def recurring_delete_view(request: HttpRequest, pk) -> HttpResponse:
    """Soft-delete a recurring transaction."""
    item = get_object_or_404(RecurringTransaction, pk=pk, user=request.user)
    if request.method == "POST":
        item.soft_delete()
        messages.info(request, f"Recurring schedule '{item.title}' deleted.")
    return redirect("recurring:list")


class RecurringTransactionViewSet(viewsets.ModelViewSet):
    """REST API ViewSet for RecurringTransactions."""

    serializer_class = RecurringTransactionSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        return RecurringTransaction.objects.filter(user=self.request.user).select_related("account")

    def perform_create(self, serializer) -> None:
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance: RecurringTransaction) -> None:
        instance.soft_delete()

    @action(detail=False, methods=["post"])
    def process_due(self, request: Request) -> Response:
        """Execute all due recurring transactions for the user."""
        count = RecurringService.execute_due_transactions(user=request.user)
        return Response({"executed_count": count})
