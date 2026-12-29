"""Django admin registration for reports."""

from django.contrib import admin

from .models import FinancialReport, ImportJob


@admin.register(FinancialReport)
class FinancialReportAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "report_type", "export_format", "row_count", "created_at")


@admin.register(ImportJob)
class ImportJobAdmin(admin.ModelAdmin):
    list_display = ("file_name", "user", "total_rows", "imported_rows", "failed_rows", "status")
