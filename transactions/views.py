"""Web and REST API views for transactions, global search, and financial calendar."""

import json
from datetime import date

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from accounts.models import Account
from core.permissions import IsOwnerOrAdmin
from core.utils import get_month_bounds

from .bulk_ops import BulkTransactionService
from .categorizer import TransactionAutoCategorizer
from .deduplication import TransactionDeduplicationService
from .models import Transaction, TransactionTag
from .serializers import (
    ExpenseCategorySerializer,
    IncomeCategorySerializer,
    TransactionSerializer,
    TransactionTagSerializer,
)
from .services import TransactionService


@login_required
def global_search_view(request: HttpRequest) -> HttpResponse:
    """Global search across transactions, accounts, budgets, savings, investments, and loans."""
    query = request.GET.get("q", "").strip()
    results = {
        "transactions": [],
        "accounts": [],
    }
    if query:
        results["transactions"] = TransactionService.filter_transactions(
            request.user, search_query=query
        )[:30]
        results["accounts"] = Account.objects.filter(
            Q(user=request.user) & (Q(name__icontains=query) | Q(institution__icontains=query))
        )[:15]
    return render(
        request,
        "transactions/global_search.html",
        {"query": query, "results": results},
    )


@login_required
def financial_calendar_view(request: HttpRequest) -> HttpResponse:
    """Financial calendar displaying transactions grouped by date."""
    today = timezone.localdate()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))
    start_date, end_date = get_month_bounds(date(year, month, 1))

    txns = TransactionService.filter_transactions(
        request.user, start_date=start_date, end_date=end_date
    )
    events = [
        {
            "id": str(t.id),
            "title": t.title,
            "date": t.transaction_date.isoformat(),
            "type": t.transaction_type,
            "amount": float(t.amount),
            "category": t.category_name,
        }
        for t in txns
    ]
    if request.headers.get("Accept") == "application/json":
        return JsonResponse({"events": events})

    return render(
        request,
        "transactions/calendar.html",
        {
            "year": year,
            "month": month,
            "events": events,
            "events_json": json.dumps(events),
        },
    )


class IncomeCategoryViewSet(viewsets.ModelViewSet):
    """API ViewSet for income categories."""

    serializer_class = IncomeCategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return TransactionService.get_available_income_categories(self.request.user)

    def perform_create(self, serializer) -> None:
        serializer.save(user=self.request.user, is_system=False)


class ExpenseCategoryViewSet(viewsets.ModelViewSet):
    """API ViewSet for expense categories."""

    serializer_class = ExpenseCategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return TransactionService.get_available_expense_categories(self.request.user)

    def perform_create(self, serializer) -> None:
        serializer.save(user=self.request.user, is_system=False)


class TransactionTagViewSet(viewsets.ModelViewSet):
    """API ViewSet for transaction tags."""

    serializer_class = TransactionTagSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        return TransactionTag.objects.filter(user=self.request.user)

    def perform_create(self, serializer) -> None:
        serializer.save(user=self.request.user)


class TransactionViewSet(viewsets.ModelViewSet):
    """REST API ViewSet for unified transactions."""

    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    filterset_fields = ["transaction_type", "account", "payment_method", "transaction_date"]
    search_fields = ["title", "merchant", "source_name", "description"]
    ordering_fields = ["transaction_date", "amount", "created_at"]

    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user).select_related(
            "account", "income_category", "expense_category"
        )

    def perform_create(self, serializer) -> None:
        data = dict(serializer.validated_data)
        tags = data.pop("tags", [])
        txn = TransactionService.record_transaction(user=self.request.user, tags=tags, **data)
        serializer.instance = txn

    def perform_update(self, serializer) -> None:
        TransactionService.update_transaction(serializer.instance, **serializer.validated_data)

    def perform_destroy(self, instance: Transaction) -> None:
        TransactionService.delete_transaction(instance)

    @action(detail=False, methods=["post"])
    def auto_categorize(self, request: Request) -> Response:
        """Suggest category locally based on title and merchant keywords."""
        categorizer = TransactionAutoCategorizer()
        return Response(
            categorizer.suggest_category(
                title=request.data.get("title", ""),
                merchant=request.data.get("merchant", ""),
                transaction_type=request.data.get("transaction_type", "expense"),
            )
        )

    @action(detail=False, methods=["get"])
    def duplicates(self, request: Request) -> Response:
        """Detect potential duplicate transactions."""
        days = int(request.query_params.get("days", 2))
        return Response({"duplicates": TransactionDeduplicationService.find_potential_duplicates(request.user, date_window_days=days)})

    @action(detail=False, methods=["post"])
    def bulk_delete(self, request: Request) -> Response:
        """Soft-delete multiple transactions and reverse balances."""
        ids = request.data.get("transaction_ids", [])
        deleted = BulkTransactionService.bulk_delete_transactions(request.user, ids)
        return Response({"deleted_count": deleted}, status=status.HTTP_200_OK)
