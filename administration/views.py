"""Web and REST API views for the Enterprise Admin Dashboard."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from audit.models import AuditLog, UserActivityLog
from audit.services import AuditService
from authentication.models import User
from core.permissions import IsAdminRole
from transactions.models import ExpenseCategory, IncomeCategory

from .diagnostics import SystemDiagnosticsService
from .services import AdminDashboardService


def _is_admin(user) -> bool:
    return bool(user.is_authenticated and user.is_admin_role)


@login_required
@user_passes_test(_is_admin)
def admin_dashboard_view(request: HttpRequest) -> HttpResponse:
    """Enterprise admin dashboard with users, system health, DB stats, categories, and audit logs."""
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_system_expense_cat":
            name = request.POST.get("name", "").strip()
            if name:
                ExpenseCategory.objects.get_or_create(user=None, name=name, defaults={"is_system": True})
                messages.success(request, f"System expense category '{name}' added.")
        elif action == "add_system_income_cat":
            name = request.POST.get("name", "").strip()
            if name:
                IncomeCategory.objects.get_or_create(user=None, name=name, defaults={"is_system": True})
                messages.success(request, f"System income category '{name}' added.")
        return redirect("administration:dashboard")

    health = AdminDashboardService.get_system_health()
    db_stats = AdminDashboardService.get_database_statistics()
    volume = AdminDashboardService.get_platform_financial_volume()
    categories = AdminDashboardService.get_system_categories()
    users = User.objects.select_related("profile").order_by("-date_joined")[:50]
    audit_logs = AuditLog.objects.select_related("user")[:30]
    activity_logs = UserActivityLog.objects.select_related("user")[:30]

    return render(
        request,
        "administration/dashboard.html",
        {
            "health": health,
            "db_stats": db_stats,
            "volume": volume,
            "categories": categories,
            "users": users,
            "audit_logs": audit_logs,
            "activity_logs": activity_logs,
        },
    )


@login_required
@user_passes_test(_is_admin)
def toggle_user_active_view(request: HttpRequest, pk) -> HttpResponse:
    """Activate or deactivate a user account."""
    target = get_object_or_404(User, pk=pk)
    if request.method == "POST" and target != request.user:
        target.is_active = not target.is_active
        target.save(update_fields=["is_active", "updated_at"])
        AuditService.log_action(
            user=request.user,
            action=AuditLog.Action.SECURITY,
            entity_type="User",
            entity_id=str(target.id),
            description=f"Toggled active status for {target.email} to {target.is_active}.",
        )
        messages.success(request, f"User {target.email} active={target.is_active}.")
    return redirect("administration:dashboard")


@login_required
@user_passes_test(_is_admin)
def update_user_role_view(request: HttpRequest, pk) -> HttpResponse:
    """Update a user's RBAC role."""
    target = get_object_or_404(User, pk=pk)
    new_role = request.POST.get("role")
    if request.method == "POST" and new_role in dict(User.Role.choices):
        old_role = target.role
        target.role = new_role
        target.is_staff = new_role == User.Role.ADMIN
        target.save(update_fields=["role", "is_staff", "updated_at"])
        AuditService.log_action(
            user=request.user,
            action=AuditLog.Action.SECURITY,
            entity_type="User",
            entity_id=str(target.id),
            description=f"Changed role for {target.email} from {old_role} to {new_role}.",
        )
        messages.success(request, f"Updated {target.email} role to {new_role}.")
    return redirect("administration:dashboard")


class AdminStatsAPIView(APIView):
    """Admin-only REST API endpoint for system health and database statistics."""

    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def get(self, request: Request) -> Response:
        return Response(
            {
                "health": AdminDashboardService.get_system_health(),
                "database": AdminDashboardService.get_database_statistics(),
                "volume": AdminDashboardService.get_platform_financial_volume(),
            }
        )


class AdminDiagnosticsAPIView(APIView):
    """Admin-only REST API endpoint for system diagnostics."""

    permission_classes = [permissions.IsAuthenticated, IsAdminRole]

    def get(self, request: Request) -> Response:
        return Response(SystemDiagnosticsService.run_diagnostics())
