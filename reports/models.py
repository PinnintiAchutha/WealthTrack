"""Database models for generated FinancialReports and CSV ImportJobs."""

from django.conf import settings
from django.db import models

from core.models import UUIDTimeStampedModel


class FinancialReport(UUIDTimeStampedModel):
    """Metadata record of a generated financial report or custom report."""

    class ReportType(models.TextChoices):
        MONTHLY = "monthly", "Monthly Summary"
        ANNUAL = "annual", "Annual Summary"
        CUSTOM = "custom", "Custom Report"
        NET_WORTH = "net_worth", "Net Worth Statement"

    class ExportFormat(models.TextChoices):
        PDF = "pdf", "PDF"
        CSV = "csv", "CSV"
        XLSX = "xlsx", "Excel (XLSX)"
        JSON = "json", "JSON Backup"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="financial_reports",
    )
    title = models.CharField(max_length=200)
    report_type = models.CharField(max_length=20, choices=ReportType.choices, default=ReportType.CUSTOM)
    export_format = models.CharField(max_length=10, choices=ExportFormat.choices, default=ExportFormat.PDF)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    row_count = models.PositiveIntegerField(default=0)
    parameters = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "wt_financial_reports"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.export_format.upper()})"


class ImportJob(UUIDTimeStampedModel):
    """Tracks CSV transaction import runs and row-level validation errors."""

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Completed With Errors"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="import_jobs",
    )
    file_name = models.CharField(max_length=255)
    total_rows = models.PositiveIntegerField(default=0)
    imported_rows = models.PositiveIntegerField(default=0)
    failed_rows = models.PositiveIntegerField(default=0)
    errors = models.JSONField(default=list, blank=True)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.COMPLETED)

    class Meta:
        db_table = "wt_import_jobs"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.file_name} ({self.imported_rows}/{self.total_rows})"
