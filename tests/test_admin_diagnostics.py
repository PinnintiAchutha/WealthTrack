"""Tests for SystemDiagnosticsService."""

import pytest

from administration.diagnostics import SystemDiagnosticsService


@pytest.mark.integration
def test_system_diagnostics_reports_zero_pending_migrations(db):
    diag = SystemDiagnosticsService.run_diagnostics()
    assert diag["health"]["status"] == "healthy"
    assert diag["pending_migrations"] == 0
    assert "database_counts" in diag
