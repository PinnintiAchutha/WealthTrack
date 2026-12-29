"""Tests for Dashboard, Analytics, Forecasting, Reports, Notifications, Audit, and Admin."""

from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from analytics.services import AnalyticsService
from dashboard.services import DashboardService
from forecasting.services import ForecastingService
from notifications.models import Notification
from notifications.services import NotificationService
from reports.models import ImportJob
from reports.services import ImportExportService
from transactions.models import ExpenseCategory, IncomeCategory, Transaction
from transactions.services import TransactionService


@pytest.mark.integration
def test_dashboard_and_analytics_health_score(standard_user, checking_account, seeded_categories):
    sal_cat = IncomeCategory.objects.filter(name="Salary").first()
    gro_cat = ExpenseCategory.objects.filter(name="Groceries").first()
    today = date.today()
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.INCOME,
        Decimal("5000.00"), "Salary", today, income_category=sal_cat
    )
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("1000.00"), "Groceries", today, expense_category=gro_cat
    )

    dash = DashboardService.get_dashboard_data(standard_user)
    assert dash["total_income"] == Decimal("5000.00")
    assert dash["total_expenses"] == Decimal("1000.00")
    assert dash["savings_rate"] == Decimal("80.00")

    health = AnalyticsService.calculate_financial_health_score(standard_user)
    assert 0 <= health["total_score"] <= 100
    assert len(health["recommendations"]) >= 1

    patterns = AnalyticsService.get_spending_patterns(standard_user)
    assert patterns["mean_expense"] == 1000.0


@pytest.mark.unit
def test_forecasting_models_clearly_labeled_as_estimates(standard_user):
    result = ForecastingService.generate_forecast(standard_user, horizon_months=6)
    assert result["is_estimate"] is True
    assert "ESTIMATE ONLY" in result["disclaimer"]
    assert len(result["forecast"]) == 6
    for row in result["forecast"]:
        assert row["is_estimate"] is True


@pytest.mark.integration
def test_csv_import_with_validation_errors(standard_user, checking_account, seeded_categories):
    csv_text = (
        "date,type,title,amount,category,merchant,notes\n"
        "2026-12-01,expense,Coffee Shop,12.50,Dining Out,Cafe,Morning\n"
        "invalid-date,expense,Bad Row,10.00,Dining Out,Cafe,Bad\n"
        "2026-12-02,income,Bonus,500.00,Salary,,Year end\n"
    )
    job = ImportExportService.import_transactions_csv(standard_user, csv_text, "test.csv", checking_account)
    assert job.total_rows == 3
    assert job.imported_rows == 2
    assert job.failed_rows == 1
    assert job.status == ImportJob.Status.PARTIAL


@pytest.mark.integration
def test_exports_csv_xlsx_pdf_and_backup_restore(standard_user, checking_account, seeded_categories):
    gro_cat = ExpenseCategory.objects.filter(name="Groceries").first()
    TransactionService.record_transaction(
        standard_user, checking_account, Transaction.TransactionType.EXPENSE,
        Decimal("88.00"), "=MaliciousFormula", date(2026, 12, 10), expense_category=gro_cat
    )

    csv_out = ImportExportService.export_transactions_csv(standard_user)
    assert "'=MaliciousFormula" in csv_out

    xlsx_bytes = ImportExportService.export_excel_workbook(standard_user)
    assert xlsx_bytes[:2] == b"PK"

    pdf_bytes = ImportExportService.generate_pdf_report(standard_user)
    assert pdf_bytes[:4] == b"%PDF"

    backup_json = ImportExportService.export_backup_json(standard_user)
    stats = ImportExportService.restore_backup_json(standard_user, backup_json)
    assert stats["transactions_restored"] == 1


@pytest.mark.integration
def test_notifications_and_admin_rbac(web_client, admin_web_client, standard_user):
    NotificationService.create_notification(
        standard_user, "Test Alert", "Body", category=Notification.Category.SYSTEM
    )
    assert Notification.objects.filter(user=standard_user, is_read=False).count() == 1
    NotificationService.mark_all_read(standard_user)
    assert Notification.objects.filter(user=standard_user, is_read=False).count() == 0

    # Non-admin denied from admin dashboard
    resp_user = web_client.get(reverse("administration:dashboard"))
    assert resp_user.status_code == 302

    # Admin allowed
    resp_admin = admin_web_client.get(reverse("administration:dashboard"))
    assert resp_admin.status_code == 200


@pytest.mark.integration
@pytest.mark.parametrize("url_name", [
    "dashboard:index",
    "analytics:index",
    "forecasting:index",
    "reports:index",
    "notifications:list",
    "audit:trail",
    "healthcheck",
])
def test_intelligence_and_ops_pages_render_200(web_client, url_name):
    resp = web_client.get(reverse(url_name))
    assert resp.status_code == 200
