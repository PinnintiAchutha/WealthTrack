"""System health, database statistics, user management, and audit monitoring."""

import platform
import time
from typing import Any

import django
from django.db import connection
from django.db.models import Sum

from accounts.models import Account
from audit.models import AuditLog, UserActivityLog
from authentication.models import User
from budgets.models import Budget
from investments.models import Investment
from loans.models import Loan
from notifications.models import Notification
from recurring.models import RecurringTransaction
from reports.models import FinancialReport, ImportJob
from savings.models import SavingsGoal
from transactions.models import ExpenseCategory, IncomeCategory, Transaction


class AdminDashboardService:
    """Service layer for enterprise admin dashboard metrics and operations."""

    @staticmethod
    def get_system_health() -> dict[str, Any]:
        """Measure database connectivity/latency and runtime versions."""
        start = time.monotonic()
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            db_ok = False
        latency_ms = round((time.monotonic() - start) * 1000.0, 2)

        return {
            "status": "healthy" if db_ok else "degraded",
            "database_connected": db_ok,
            "database_engine": connection.vendor,
            "db_latency_ms": latency_ms,
            "python_version": platform.python_version(),
            "django_version": django.get_version(),
        }

    @staticmethod
    def get_database_statistics() -> dict[str, int]:
        """Collect row counts across core WealthTrack tables."""
        return {
            "users": User.objects.count(),
            "active_users": User.objects.filter(is_active=True).count(),
            "accounts": Account.objects.count(),
            "transactions": Transaction.objects.count(),
            "budgets": Budget.objects.count(),
            "savings_goals": SavingsGoal.objects.count(),
            "investments": Investment.objects.count(),
            "loans": Loan.objects.count(),
            "recurring_schedules": RecurringTransaction.objects.count(),
            "notifications": Notification.objects.count(),
            "reports": FinancialReport.objects.count(),
            "import_jobs": ImportJob.objects.count(),
            "audit_logs": AuditLog.objects.count(),
            "activity_logs": UserActivityLog.objects.count(),
        }

    @staticmethod
    def get_platform_financial_volume() -> dict[str, str]:
        """Aggregate total platform transaction volume (anonymized)."""
        inc = Transaction.objects.filter(transaction_type="income").aggregate(total=Sum("amount"))["total"] or 0
        exp = Transaction.objects.filter(transaction_type="expense").aggregate(total=Sum("amount"))["total"] or 0
        return {
            "total_income_volume": f"{inc:,.2f}",
            "total_expense_volume": f"{exp:,.2f}",
        }

    @staticmethod
    def get_system_categories() -> dict[str, Any]:
        """Return system income and expense categories."""
        return {
            "income_categories": IncomeCategory.objects.filter(is_system=True),
            "expense_categories": ExpenseCategory.objects.filter(is_system=True),
        }
