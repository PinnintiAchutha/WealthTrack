"""Web and REST API views for Debt and Loan Management."""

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

from .credit_card_simulator import CreditCardPayoffSimulator
from .forms import LoanForm, LoanPaymentForm
from .models import Loan, LoanPayment
from .refinance import LoanRefinanceSimulator
from .serializers import LoanPaymentSerializer, LoanSerializer
from .services import LoanService


@login_required
def loan_list_view(request: HttpRequest) -> HttpResponse:
    """Loans & Debt Management page with EMI calculator, schedule, and payments."""
    form = LoanForm(request.POST or None)
    payment_form = LoanPaymentForm(request.user, initial={"payment_date": timezone.localdate()})

    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "create_loan" and form.is_valid():
            loan = form.save(commit=False)
            loan.user = request.user
            loan.emi_amount = LoanService.calculate_emi(
                loan.principal_amount, loan.annual_interest_rate, loan.tenure_months
            )
            loan.save()
            messages.success(request, f"Loan '{loan.name}' added (EMI: {loan.emi_amount}).")
            return redirect("loans:list")
        if action_type == "record_payment":
            payment_form = LoanPaymentForm(request.user, request.POST)
            if payment_form.is_valid():
                LoanService.record_payment(
                    user=request.user,
                    loan=payment_form.cleaned_data["loan"],
                    amount_paid=payment_form.cleaned_data["amount_paid"],
                    payment_date=payment_form.cleaned_data["payment_date"],
                    notes=payment_form.cleaned_data.get("notes", ""),
                )
                messages.success(request, "Loan payment recorded.")
                return redirect("loans:list")

    summary = LoanService.get_debt_summary(request.user)
    recent_payments = LoanPayment.objects.filter(user=request.user).select_related("loan")[:15]

    loan_labels = [ln.name for ln in summary["loans"]]
    loan_outstanding = [float(ln.outstanding_balance) for ln in summary["loans"]]
    loan_paid = [float(ln.paid_principal) for ln in summary["loans"]]

    return render(
        request,
        "loans/loan_list.html",
        {
            "form": form,
            "payment_form": payment_form,
            "summary": summary,
            "recent_payments": recent_payments,
            "chart_labels_json": json.dumps(loan_labels),
            "chart_outstanding_json": json.dumps(loan_outstanding),
            "chart_paid_json": json.dumps(loan_paid),
        },
    )


@login_required
def loan_detail_view(request: HttpRequest, pk) -> HttpResponse:
    """View amortization schedule and payment history for a single loan."""
    loan = get_object_or_404(Loan, pk=pk, user=request.user)
    schedule = LoanService.generate_amortization_schedule(
        loan.outstanding_balance if loan.outstanding_balance > 0 else loan.principal_amount,
        loan.annual_interest_rate,
        loan.tenure_months,
        loan.start_date,
    )
    payments = loan.payments.all()[:24]
    return render(
        request,
        "loans/loan_detail.html",
        {"loan": loan, "schedule": schedule[:36], "payments": payments},
    )


@login_required
def loan_delete_view(request: HttpRequest, pk) -> HttpResponse:
    """Soft-delete a loan."""
    loan = get_object_or_404(Loan, pk=pk, user=request.user)
    if request.method == "POST":
        loan.soft_delete()
        messages.info(request, f"Loan '{loan.name}' deleted.")
    return redirect("loans:list")


class LoanViewSet(viewsets.ModelViewSet):
    """REST API ViewSet for Loans."""

    serializer_class = LoanSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]

    def get_queryset(self):
        return Loan.objects.filter(user=self.request.user)

    def perform_create(self, serializer) -> None:
        emi = LoanService.calculate_emi(
            serializer.validated_data["principal_amount"],
            serializer.validated_data.get("annual_interest_rate", 0),
            serializer.validated_data.get("tenure_months", 12),
        )
        serializer.save(user=self.request.user, emi_amount=emi)

    def perform_destroy(self, instance: Loan) -> None:
        instance.soft_delete()

    @action(detail=True, methods=["get"])
    def schedule(self, request: Request, pk=None) -> Response:
        """Return amortization schedule for a loan."""
        loan = self.get_object()
        sched = LoanService.generate_amortization_schedule(
            loan.principal_amount, loan.annual_interest_rate, loan.tenure_months, loan.start_date
        )
        return Response({"loan": loan.name, "emi": str(loan.emi_amount), "schedule": sched})

    @action(detail=True, methods=["post"])
    def pay(self, request: Request, pk=None) -> Response:
        """Record a payment on a loan."""
        loan = self.get_object()
        serializer = LoanPaymentSerializer(data={**request.data, "loan": loan.id})
        serializer.is_valid(raise_exception=True)
        payment = LoanService.record_payment(
            user=request.user,
            loan=loan,
            amount_paid=serializer.validated_data["amount_paid"],
            payment_date=serializer.validated_data.get("payment_date"),
            notes=serializer.validated_data.get("notes", ""),
        )
        return Response(LoanPaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def prepayment_simulation(self, request: Request, pk=None) -> Response:
        """Simulate extra monthly principal payments on a loan."""
        from decimal import Decimal

        loan = self.get_object()
        extra = Decimal(str(request.data.get("extra_monthly_payment", "100")))
        return Response(
            LoanRefinanceSimulator.simulate_prepayment(
                loan.outstanding_balance, loan.annual_interest_rate, loan.tenure_months, extra
            )
        )

    @action(detail=True, methods=["post"])
    def refinance_comparison(self, request: Request, pk=None) -> Response:
        """Compare current loan against a refinancing offer."""
        from decimal import Decimal

        loan = self.get_object()
        return Response(
            LoanRefinanceSimulator.compare_refinance(
                loan.outstanding_balance,
                loan.annual_interest_rate,
                loan.tenure_months,
                Decimal(str(request.data.get("new_rate_pct", loan.annual_interest_rate))),
                int(request.data.get("new_tenure_months", loan.tenure_months)),
                Decimal(str(request.data.get("closing_costs", "0"))),
            )
        )

    @action(detail=False, methods=["post"])
    def credit_card_payoff(self, request: Request) -> Response:
        """Simulate minimum-payment vs fixed-payment credit card payoff."""
        from decimal import Decimal

        return Response(
            CreditCardPayoffSimulator.simulate_payoff(
                balance=Decimal(str(request.data.get("balance", "1000"))),
                apr_pct=Decimal(str(request.data.get("apr_pct", "20"))),
                fixed_monthly_payment=Decimal(str(request.data.get("fixed_monthly_payment", "100"))),
            )
        )
