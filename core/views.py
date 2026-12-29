"""Web and REST API views for WealthTrack offline financial calculators hub."""

from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.services import AccountService
from dashboard.services import DashboardService
from investments.services import InvestmentService
from loans.services import LoanService

from .calculators import FinancialCalculators
from .currency_converter import REFERENCE_RATES_TO_USD, OfflineCurrencyConverter
from .financial_ratios import FinancialRatiosEngine
from .net_worth_projections import NetWorthProjectionEngine
from .retirement_planner import RetirementPlanner
from .tax_engine import PROGRESSIVE_SCHEDULES, OfflineTaxEstimator


@login_required
def calculators_hub_view(request: HttpRequest) -> HttpResponse:
    """Interactive offline financial calculators hub."""
    ci_result = None
    tax_result = None
    fire_result = None
    fx_result = None

    calc_type = request.POST.get("calc_type") if request.method == "POST" else None
    if calc_type == "compound":
        ci_result = FinancialCalculators.compound_interest(
            principal=Decimal(request.POST.get("principal", "10000")),
            annual_rate_pct=Decimal(request.POST.get("rate", "8")),
            years=int(request.POST.get("years", "10")),
            monthly_contribution=Decimal(request.POST.get("monthly", "500")),
        )
    elif calc_type == "tax":
        tax_result = OfflineTaxEstimator.estimate_income_tax(
            gross_annual_income=Decimal(request.POST.get("gross_income", "85000")),
            regime=request.POST.get("regime", "US_SINGLE"),
            additional_deductions=Decimal(request.POST.get("deductions", "0")),
        )
    elif calc_type == "fire":
        fire_result = RetirementPlanner.calculate_fire_targets(
            annual_expenses=Decimal(request.POST.get("annual_expenses", "40000")),
            safe_withdrawal_rate_pct=Decimal(request.POST.get("swr", "4.0")),
        )
    elif calc_type == "fx":
        conv = OfflineCurrencyConverter()
        fx_result = {
            "amount": Decimal(request.POST.get("amount", "1000")),
            "from": request.POST.get("from_currency", "USD"),
            "to": request.POST.get("to_currency", "EUR"),
            "converted": conv.convert(
                Decimal(request.POST.get("amount", "1000")),
                request.POST.get("from_currency", "USD"),
                request.POST.get("to_currency", "EUR"),
            ),
        }

    acc_summary = AccountService.get_account_summary(request.user)
    dash = DashboardService.get_dashboard_data(request.user)
    debt = LoanService.get_debt_summary(request.user)
    portfolio = InvestmentService.get_portfolio_summary(request.user)

    ratios = FinancialRatiosEngine.evaluate_all(
        liquid_assets=acc_summary["total_assets"],
        total_assets=acc_summary["total_assets"],
        total_liabilities=acc_summary["total_liabilities"],
        portfolio_value=portfolio["total_value"],
        monthly_income=dash["total_income"],
        monthly_expenses=dash["total_expenses"],
        monthly_debt_payments=debt["total_monthly_emi"],
    )

    return render(
        request,
        "core/calculators.html",
        {
            "ci_result": ci_result,
            "tax_result": tax_result,
            "fire_result": fire_result,
            "fx_result": fx_result,
            "ratios": ratios,
            "regimes": sorted(PROGRESSIVE_SCHEDULES.keys()),
            "currencies": sorted(REFERENCE_RATES_TO_USD.keys()),
        },
    )


class CompoundInterestAPIView(APIView):
    """API endpoint for compound interest projection."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request: Request) -> Response:
        res = FinancialCalculators.compound_interest(
            principal=Decimal(str(request.data.get("principal", "0"))),
            annual_rate_pct=Decimal(str(request.data.get("annual_rate_pct", "7"))),
            years=int(request.data.get("years", 10)),
            monthly_contribution=Decimal(str(request.data.get("monthly_contribution", "0"))),
        )
        return Response({k: str(v) for k, v in res.items()})


class TaxEstimateAPIView(APIView):
    """API endpoint for offline progressive tax estimation."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request: Request) -> Response:
        res = OfflineTaxEstimator.estimate_income_tax(
            gross_annual_income=Decimal(str(request.data.get("gross_annual_income", "0"))),
            regime=request.data.get("regime", "US_SINGLE"),
            additional_deductions=Decimal(str(request.data.get("additional_deductions", "0"))),
        )
        return Response(res)


class NetWorthProjectionAPIView(APIView):
    """API endpoint for multi-scenario net worth projections."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        years = int(request.query_params.get("years", 10))
        acc_summary = AccountService.get_account_summary(request.user)
        dash = DashboardService.get_dashboard_data(request.user)
        debt = LoanService.get_debt_summary(request.user)
        return Response(
            NetWorthProjectionEngine.project_all_scenarios(
                starting_assets=acc_summary["total_assets"],
                starting_liabilities=acc_summary["total_liabilities"],
                monthly_savings_addition=max(Decimal("0.00"), dash["monthly_savings"]),
                monthly_debt_paydown=debt["total_monthly_emi"],
                years=years,
            )
        )
