"""Web and API views for Expense Management."""

from datetime import date
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.exceptions import WealthTrackError
from transactions.models import Transaction
from transactions.services import TransactionService

from .forms import ExpenseCategoryForm, ExpenseForm
from .services import ExpenseService


def _parse_optional_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        return None


@login_required
def expense_list_view(request: HttpRequest) -> HttpResponse:
    """Expense management page with search, filters, merchant tracking, and CRUD."""
    today = timezone.localdate()
    search_q = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip() or None
    payment_method = request.GET.get("payment_method", "").strip() or None
    start_date = _parse_optional_date(request.GET.get("start_date"))
    end_date = _parse_optional_date(request.GET.get("end_date"))

    form = ExpenseForm(request.user, initial={"transaction_date": today})
    cat_form = ExpenseCategoryForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_expense":
            form = ExpenseForm(request.user, request.POST)
            if form.is_valid():
                try:
                    TransactionService.record_transaction(
                        user=request.user,
                        account=form.cleaned_data["account"],
                        transaction_type=Transaction.TransactionType.EXPENSE,
                        amount=form.cleaned_data["amount"],
                        title=form.cleaned_data["title"],
                        transaction_date=form.cleaned_data["transaction_date"],
                        expense_category=form.cleaned_data["expense_category"],
                        payment_method=form.cleaned_data["payment_method"],
                        merchant=form.cleaned_data.get("merchant", ""),
                        reference_number=form.cleaned_data.get("reference_number", ""),
                        notes=form.cleaned_data.get("notes", ""),
                    )
                    messages.success(request, "Expense recorded successfully.")
                    return redirect("expenses:list")
                except WealthTrackError as exc:
                    messages.error(request, exc.message)
        elif action == "add_category":
            cat_form = ExpenseCategoryForm(request.POST)
            if cat_form.is_valid():
                ExpenseService.create_custom_category(
                    user=request.user,
                    name=cat_form.cleaned_data["name"],
                    is_essential=cat_form.cleaned_data["is_essential"],
                    color=cat_form.cleaned_data["color"],
                )
                messages.success(request, "Custom expense category added.")
                return redirect("expenses:list")

    qs = ExpenseService.get_expense_queryset(
        request.user,
        start_date=start_date,
        end_date=end_date,
        category_id=category_id,
        payment_method=payment_method,
        search_query=search_q,
    )
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    summary = ExpenseService.get_monthly_summary(request.user, year=today.year, month=today.month)
    categories = TransactionService.get_available_expense_categories(request.user)

    cat_labels = [c["expense_category__name"] or "Uncategorized" for c in summary["by_category"]]
    cat_values = [float(c["total"]) for c in summary["by_category"]]
    cat_colors = [c["expense_category__color"] or "#dc2626" for c in summary["by_category"]]

    return render(
        request,
        "expenses/expense_list.html",
        {
            "page_obj": page_obj,
            "form": form,
            "cat_form": cat_form,
            "summary": summary,
            "categories": categories,
            "payment_methods": Transaction.PaymentMethod.choices,
            "search_q": search_q,
            "selected_category": category_id or "",
            "selected_payment_method": payment_method or "",
            "chart_labels_json": json.dumps(cat_labels),
            "chart_values_json": json.dumps(cat_values),
            "chart_colors_json": json.dumps(cat_colors),
        },
    )


@login_required
def expense_edit_view(request: HttpRequest, pk) -> HttpResponse:
    """Edit an existing expense record."""
    txn = get_object_or_404(
        Transaction, pk=pk, user=request.user, transaction_type=Transaction.TransactionType.EXPENSE
    )
    initial = {
        "account": txn.account,
        "expense_category": txn.expense_category,
        "title": txn.title,
        "amount": txn.amount,
        "transaction_date": txn.transaction_date,
        "merchant": txn.merchant,
        "payment_method": txn.payment_method,
        "reference_number": txn.reference_number,
        "notes": txn.notes,
    }
    form = ExpenseForm(request.user, request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        TransactionService.update_transaction(txn, **form.cleaned_data)
        messages.success(request, "Expense record updated.")
        return redirect("expenses:list")
    return render(request, "expenses/expense_form.html", {"form": form, "transaction": txn})


@login_required
def expense_delete_view(request: HttpRequest, pk) -> HttpResponse:
    """Delete an expense record and reverse account balance."""
    txn = get_object_or_404(
        Transaction, pk=pk, user=request.user, transaction_type=Transaction.TransactionType.EXPENSE
    )
    if request.method == "POST":
        TransactionService.delete_transaction(txn)
        messages.info(request, "Expense record deleted.")
    return redirect("expenses:list")


class ExpenseSummaryAPIView(APIView):
    """API endpoint returning monthly expense breakdown by category, merchant, and payment method."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        today = timezone.localdate()
        year = int(request.query_params.get("year", today.year))
        month = int(request.query_params.get("month", today.month))
        return Response(ExpenseService.get_monthly_summary(request.user, year=year, month=month))
