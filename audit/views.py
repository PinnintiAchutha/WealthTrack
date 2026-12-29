"""Web and API views for viewing personal audit trail and activity history."""

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from rest_framework import permissions, viewsets

from .models import AuditLog, UserActivityLog
from .serializers import AuditLogSerializer, UserActivityLogSerializer


@login_required
def audit_trail_view(request: HttpRequest) -> HttpResponse:
    """Display paginated audit logs and activity history for the current user."""
    logs_qs = AuditLog.objects.filter(user=request.user)
    action_filter = request.GET.get("action")
    if action_filter:
        logs_qs = logs_qs.filter(action=action_filter)

    paginator = Paginator(logs_qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    recent_activity = UserActivityLog.objects.filter(user=request.user)[:20]

    return render(
        request,
        "audit/audit_trail.html",
        {
            "page_obj": page_obj,
            "recent_activity": recent_activity,
            "action_filter": action_filter or "",
            "action_choices": AuditLog.Action.choices,
        },
    )


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API for user's audit logs."""

    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["action", "severity", "entity_type"]
    search_fields = ["description", "entity_type"]

    def get_queryset(self):
        if self.request.user.is_admin_role:
            return AuditLog.objects.all()
        return AuditLog.objects.filter(user=self.request.user)


class UserActivityViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only API for user's activity history."""

    serializer_class = UserActivityLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UserActivityLog.objects.filter(user=self.request.user)
