"""Web and REST API views for Reports, Import/Export, and Backup/Restore."""

from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Account

from .models import FinancialReport, ImportJob
from .query_builder import CustomReportBuilder
from .services import ImportExportService
from .tax_summary import TaxSummaryReportService


def _parse_date(val: str | None) -> date | None:
    if not val:
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        return None


@login_required
def reports_view(request: HttpRequest) -> HttpResponse:
    """Reports, CSV import wizard, custom report builder, and backup/restore page."""
    accounts = Account.objects.filter(user=request.user, is_active=True)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "import_csv":
            csv_file = request.FILES.get("csv_file")
            account_id = request.POST.get("account")
            account = accounts.filter(pk=account_id).first()
            if not csv_file or not account:
                messages.error(request, "Please select a CSV file and a target account.")
            else:
                content = csv_file.read().decode("utf-8-sig", errors="replace")
                job = ImportExportService.import_transactions_csv(
                    request.user, content, csv_file.name, account
                )
                messages.success(
                    request,
                    f"Import finished: {job.imported_rows} imported, {job.failed_rows} failed.",
                )
            return redirect("reports:index")

        if action == "restore_backup":
            backup_file = request.FILES.get("backup_file")
            if not backup_file:
                messages.error(request, "Please upload a JSON backup file.")
            else:
                try:
                    stats = ImportExportService.restore_backup_json(
                        request.user, backup_file.read().decode("utf-8")
                    )
                    messages.success(
                        request,
                        f"Restored {stats['accounts_restored']} accounts and "
                        f"{stats['transactions_restored']} transactions.",
                    )
                except Exception as exc:
                    messages.error(request, f"Backup restoration failed: {exc}")
            return redirect("reports:index")

    recent_reports = FinancialReport.objects.filter(user=request.user)[:15]
    import_jobs = ImportJob.objects.filter(user=request.user)[:10]

    return render(
        request,
        "reports/reports.html",
        {
            "accounts": accounts,
            "recent_reports": recent_reports,
            "import_jobs": import_jobs,
        },
    )


@login_required
def export_csv_view(request: HttpRequest) -> HttpResponse:
    """Download transactions CSV."""
    start_date = _parse_date(request.GET.get("start_date"))
    end_date = _parse_date(request.GET.get("end_date"))
    txn_type = request.GET.get("type") or None
    csv_data = ImportExportService.export_transactions_csv(
        request.user, start_date=start_date, end_date=end_date, transaction_type=txn_type
    )
    response = HttpResponse(csv_data, content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="wealthtrack_transactions.csv"'
    return response


@login_required
def export_xlsx_view(request: HttpRequest) -> HttpResponse:
    """Download styled multi-sheet Excel workbook."""
    start_date = _parse_date(request.GET.get("start_date"))
    end_date = _parse_date(request.GET.get("end_date"))
    xlsx_bytes = ImportExportService.export_excel_workbook(
        request.user, start_date=start_date, end_date=end_date
    )
    response = HttpResponse(
        xlsx_bytes,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="wealthtrack_workbook.xlsx"'
    return response


@login_required
def export_pdf_view(request: HttpRequest) -> HttpResponse:
    """Download PDF financial report."""
    start_date = _parse_date(request.GET.get("start_date"))
    end_date = _parse_date(request.GET.get("end_date"))
    pdf_bytes = ImportExportService.generate_pdf_report(
        request.user, start_date=start_date, end_date=end_date
    )
    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="wealthtrack_report.pdf"'
    return response


@login_required
def export_backup_view(request: HttpRequest) -> HttpResponse:
    """Download full JSON data backup."""
    json_data = ImportExportService.export_backup_json(request.user)
    response = HttpResponse(json_data, content_type="application/json")
    response["Content-Disposition"] = 'attachment; filename="wealthtrack_backup.json"'
    return response


class ImportCSVAPIView(APIView):
    """API endpoint for CSV transaction import."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request: Request) -> Response:
        csv_text = request.data.get("csv_content", "")
        account_id = request.data.get("account_id")
        account = Account.objects.filter(user=request.user, pk=account_id).first()
        if not csv_text or not account:
            return Response(
                {"error": "csv_content and valid account_id are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        job = ImportExportService.import_transactions_csv(request.user, csv_text, "api_import.csv", account)
        return Response(
            {
                "id": str(job.id),
                "status": job.status,
                "total_rows": job.total_rows,
                "imported_rows": job.imported_rows,
                "failed_rows": job.failed_rows,
                "errors": job.errors,
            }
        )


class CustomReportAPIView(APIView):
    """API endpoint for Custom Report Builder dynamic aggregations."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        group_by = request.query_params.get("group_by", "payment_method")
        txn_type = request.query_params.get("transaction_type") or None
        return Response(CustomReportBuilder.build_report(request.user, group_by=group_by, transaction_type=txn_type))


class TaxSummaryAPIView(APIView):
    """API endpoint for annual tax summary estimation."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        year = request.query_params.get("year")
        regime = request.query_params.get("regime", "US_SINGLE")
        return Response(
            TaxSummaryReportService.generate_annual_tax_summary(
                request.user, year=int(year) if year else None, regime=regime
            )
        )
