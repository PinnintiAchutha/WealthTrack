"""REST API URLs for administration."""

from django.urls import path

from .views import AdminDiagnosticsAPIView, AdminStatsAPIView

urlpatterns = [
    path("stats/", AdminStatsAPIView.as_view(), name="admin-stats"),
    path("diagnostics/", AdminDiagnosticsAPIView.as_view(), name="admin-diagnostics"),
]
