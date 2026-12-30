"""Web and REST API views for Notification Center."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from .digest import FinancialDigestService
from .models import Notification
from .serializers import NotificationSerializer
from .services import NotificationService


@login_required
def notification_list_view(request: HttpRequest) -> HttpResponse:
    """Notification Center page."""
    if request.method == "POST":
        action_type = request.POST.get("action")
        if action_type == "mark_all_read":
            NotificationService.mark_all_read(request.user)
            messages.success(request, "All notifications marked as read.")
        elif action_type == "sync":
            count = NotificationService.sync_user_notifications(request.user)
            messages.info(request, f"Checked rules and generated {count} new notification(s).")
        return redirect("notifications:list")

    NotificationService.sync_user_notifications(request.user)
    notifications_qs = Notification.objects.filter(user=request.user)
    unread_count = notifications_qs.filter(is_read=False).count()

    return render(
        request,
        "notifications/notification_list.html",
        {"notifications": notifications_qs[:50], "unread_count": unread_count},
    )


@login_required
def mark_notification_read_view(request: HttpRequest, pk) -> HttpResponse:
    """Mark a single notification as read."""
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    if request.method == "POST":
        notif.mark_read()
    return redirect("notifications:list")


class NotificationViewSet(viewsets.ModelViewSet):
    """REST API ViewSet for Notifications."""

    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    @action(detail=True, methods=["post"])
    def mark_read(self, request: Request, pk=None) -> Response:
        notif = self.get_object()
        notif.mark_read()
        return Response(NotificationSerializer(notif).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request: Request) -> Response:
        updated = NotificationService.mark_all_read(request.user)
        return Response({"marked_read": updated})

    @action(detail=False, methods=["get"])
    def digest(self, request: Request) -> Response:
        days = int(request.query_params.get("days", 7))
        return Response(FinancialDigestService.build_digest(request.user, days=days))
