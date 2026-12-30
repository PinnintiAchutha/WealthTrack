"""System diagnostics and integrity verification service for Admin Console."""

from typing import Any

from django.db.migrations.executor import MigrationExecutor
from django.db import connections
from django.utils import timezone

from accounts.models import Account
from administration.services import AdminDashboardService
from transactions.models import Transaction


class SystemDiagnosticsService:
    """Collects migration status, data integrity checks, and runtime diagnostics."""

    @staticmethod
    def run_diagnostics() -> dict[str, Any]:
        """Execute non-destructive system health and migration checks."""
        conn = connections["default"]
        executor = MigrationExecutor(conn)
        plan = executor.migration_plan(executor.loader.graph.leaf_nodes())

        inactive_account_txns = Transaction.objects.filter(account__is_active=False).count()
        return {
            "generated_at": timezone.now().isoformat(),
            "health": AdminDashboardService.get_system_health(),
            "database_counts": AdminDashboardService.get_database_statistics(),
            "pending_migrations": len(plan),
            "integrity": {
                "transactions_on_archived_accounts": inactive_account_txns,
                "active_accounts": Account.objects.filter(is_active=True).count(),
            },
        }
