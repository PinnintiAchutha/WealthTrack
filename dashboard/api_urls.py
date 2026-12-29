"""REST API URLs for dashboard."""

from django.urls import path

from .views import DashboardSummaryAPIView

urlpatterns = [
    path("summary/", DashboardSummaryAPIView.as_view(), name="dashboard-summary"),
]
