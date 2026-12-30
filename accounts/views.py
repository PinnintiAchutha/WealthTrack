"""Web and REST API views for multi-account management."""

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

from .credit_analytics import CreditUtilizationService
from .forms import AccountForm, AccountTransferForm
from .grouping import AccountGroupingService
from .models import Account, AccountTransfer
from .reconciliation import AccountReconciliationService, StatementLine
from .serializers import AccountSerializer, AccountTransferSerializer
from .services import AccountService


@login_required
def account_list_view(request: HttpRequest) -> HttpResponse:
    """Display all financial accounts, net worth summary, and transfer form."""
    accounts = Account.objects.filter(user=request.user)
    summary = AccountService.get_account_summary(request.user)
    transfers = AccountTransfer.objects.filter(user=request.user).select_related("from_account", "to_account")[:15]

    form = AccountForm(request.POST or None)
    transfer_form = AccountTransferForm(request.user, initial={"transfer_date": timezone.localdate()})

    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "create_account" and form.is_valid():
            AccountService.create_account(request.user, **form.cleaned_data)
            messages.success(request, "Account created successfully.")
            return redirect("accounts:list")
        if action_type == "transfer":
            transfer_form = AccountTransferForm(request.user, request.POST)
            if transfer_form.is_valid():
                try:
                    AccountService.transfer_funds(
                        user=request.user,
                        from_account=transfer_form.cleaned_data["from_account"],
                        to_account=transfer_form.cleaned_data["to_account"],
                        amount=transfer_form.cleaned_data["amount"],
                        transfer_date=transfer_form.cleaned_data["transfer_date"],
                        reference=transfer_form.cleaned_data.get("reference", ""),
                        notes=transfer_form.cleaned_data.get("notes", ""),
                    )
                    messages.success(request, "Funds transferred successfully.")
                    return redirect("accounts:list")
                except WealthTrackError as exc:
                    messages.error(request, exc.message)

    return render(
        request,
        "accounts/account_list.html",
        {
            "accounts": accounts,
            "summary": summary,
            "transfers": transfers,
            "form": form,
            "transfer_form": transfer_form,
        },
    )


@login_required
def account_edit_view(request: HttpRequest, pk) -> HttpResponse:
    """Edit an existing financial account."""
    account = get_object_or_404(Account, pk=pk, user=request.user)
    form = AccountForm(request.POST or None, instance=account)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Account '{account.name}' updated.")
        return redirect("accounts:list")
    return render(request, "accounts/account_form.html", {"form": form, "account": account})


@login_required
def account_delete_view(request: HttpRequest, pk) -> HttpResponse:
    """Soft-delete an account."""
    account = get_object_or_404(Account, pk=pk, user=request.user)
    if request.method == "POST":
        account.soft_delete()
        messages.info(request, f"Account '{account.name}' archived.")
    return redirect("accounts:list")


class AccountViewSet(viewsets.ModelViewSet):
    """REST API ViewSet for user financial accounts."""

    serializer_class = AccountSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    filterset_fields = ["account_type", "currency", "is_active"]
    search_fields = ["name", "institution"]
    ordering_fields = ["name", "balance", "created_at"]

    def get_queryset(self):
        return Account.objects.filter(user=self.request.user)

    def perform_create(self, serializer) -> None:
        AccountService.create_account(self.request.user, **serializer.validated_data)

    def perform_destroy(self, instance: Account) -> None:
        instance.soft_delete()

    @action(detail=False, methods=["get"])
    def summary(self, request: Request) -> Response:
        """Return net worth, total assets, and total liabilities."""
        return Response(AccountService.get_account_summary(request.user))

    @action(detail=False, methods=["post"])
    def transfer(self, request: Request) -> Response:
        """Execute an atomic transfer between two accounts."""
        serializer = AccountTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transfer = AccountService.transfer_funds(
            user=request.user,
            from_account=serializer.validated_data["from_account"],
            to_account=serializer.validated_data["to_account"],
            amount=serializer.validated_data["amount"],
            transfer_date=serializer.validated_data.get("transfer_date"),
            reference=serializer.validated_data.get("reference", ""),
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(AccountTransferSerializer(transfer).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def credit_utilization(self, request: Request) -> Response:
        """Return per-card and aggregate credit utilization analytics."""
        return Response(CreditUtilizationService.get_user_credit_summary(request.user))

    @action(detail=False, methods=["get"])
    def grouped(self, request: Request) -> Response:
        """Return accounts grouped by Liquid Cash, Credit, and Brokerage."""
        target = request.query_params.get("currency", "USD")
        return Response(AccountGroupingService.get_grouped_accounts(request.user, target_currency=target))

    @action(detail=True, methods=["post"])
    def reconcile(self, request: Request, pk=None) -> Response:
        """Reconcile an account against submitted statement lines."""
        from datetime import date
        from decimal import Decimal

        account = self.get_object()
        raw_lines = request.data.get("lines", [])
        lines = [
            StatementLine(
                entry_date=date.fromisoformat(ln["date"]),
                amount=Decimal(str(ln["amount"])),
                transaction_type=ln["type"],
                description=ln.get("description", ""),
            )
            for ln in raw_lines
        ]
        ending_balance = Decimal(str(request.data.get("statement_ending_balance", account.balance)))
        return Response(AccountReconciliationService.reconcile_account(account, lines, ending_balance))
