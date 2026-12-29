"""Web and API views for Income Management."""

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

from .forms import IncomeCategoryForm, IncomeForm
from .services import IncomeService


@login_required
def income_list_view(request: HttpRequest) -> HttpResponse:
    """Income management page with summary cards, yearly chart, and CRUD."""
    today = timezone.localdate()
    year = int(request.GET.get("year", today.year))
    month = int(request.GET.get("month", today.month))
    search_q = request.GET.get("q", "").strip()

    form = IncomeForm(request.user, initial={"transaction_date": today})
    cat_form = IncomeCategoryForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_income":
            form = IncomeForm(request.user, request.POST)
            if form.is_valid():
                try:
                    TransactionService.record_transaction(
                        user=request.user,
                        account=form.cleaned_data["account"],
                        transaction_type=Transaction.TransactionType.INCOME,
                        amount=form.cleaned_data["amount"],
                        title=form.cleaned_data["title"],
                        transaction_date=form.cleaned_data["transaction_date"],
                        income_category=form.cleaned_data["income_category"],
                        payment_method=form.cleaned_data["payment_method"],
                        source_name=form.cleaned_data.get("source_name", ""),
                        reference_number=form.cleaned_data.get("reference_number", ""),
                        notes=form.cleaned_data.get("notes", ""),
                    )
                    messages.success(request, "Income recorded successfully.")
                    return redirect("income:list")
                except WealthTrackError as exc:
                    messages.error(request, exc.message)
        elif action == "add_category":
            cat_form = IncomeCategoryForm(request.POST)
            if cat_form.is_valid():
                IncomeService.create_custom_category(
                    user=request.user,
                    name=cat_form.cleaned_data["name"],
                    income_type=cat_form.cleaned_data["income_type"],
                    color=cat_form.cleaned_data["color"],
                )
                messages.success(request, "Custom income category added.")
                return redirect("income:list")

    qs = IncomeService.get_income_queryset(request.user)
    if search_q:
        qs = TransactionService.filter_transactions(
            request.user,
            transaction_type=Transaction.TransactionType.INCOME,
            search_query=search_q,
        )

    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page"))

    monthly_summary = IncomeService.get_monthly_summary(request.user, year=year, month=month)
    yearly_report = IncomeService.get_yearly_report(request.user, year=year)

    return render(
        request,
        "income/income_list.html",
        {
            "page_obj": page_obj,
            "form": form,
            "cat_form": cat_form,
            "monthly_summary": monthly_summary,
            "yearly_report": yearly_report,
            "monthly_series_json": json.dumps(yearly_report["monthly_series"]),
            "search_q": search_q,
        },
    )


@login_required
def income_edit_view(request: HttpRequest, pk) -> HttpResponse:
    """Edit an existing income record."""
    txn = get_object_or_404(
        Transaction, pk=pk, user=request.user, transaction_type=Transaction.TransactionType.INCOME
    )
    initial = {
        "account": txn.account,
        "income_category": txn.income_category,
        "title": txn.title,
        "amount": txn.amount,
        "transaction_date": txn.transaction_date,
        "source_name": txn.source_name,
        "payment_method": txn.payment_method,
        "reference_number": txn.reference_number,
        "notes": txn.notes,
    }
    form = IncomeForm(request.user, request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        TransactionService.update_transaction(txn, **form.cleaned_data)
        messages.success(request, "Income record updated.")
        return redirect("income:list")
    return render(request, "income/income_form.html", {"form": form, "transaction": txn})


@login_required
def income_delete_view(request: HttpRequest, pk) -> HttpResponse:
    """Delete an income record and reverse account balance."""
    txn = get_object_or_404(
        Transaction, pk=pk, user=request.user, transaction_type=Transaction.TransactionType.INCOME
    )
    if request.method == "POST":
        TransactionService.delete_transaction(txn)
        messages.info(request, "Income record deleted.")
    return redirect("income:list")


class IncomeSummaryAPIView(APIView):
    """API endpoint returning monthly and yearly income summaries."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        today = timezone.localdate()
        year = int(request.query_params.get("year", today.year))
        month = int(request.query_params.get("month", today.month))
        return Response(
            {
                "monthly": IncomeService.get_monthly_summary(request.user, year=year, month=month),
                "yearly": IncomeService.get_yearly_report(request.user, year=year),
            }
        )
