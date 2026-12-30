"""REST API URLs for dashboard."""

from django.urls import path

from .views import CashFlowWaterfallAPIView, DashboardSummaryAPIView

urlpatterns = [
    path("summary/", DashboardSummaryAPIView.as_view(), name="dashboard-summary"),
    path("waterfall/", CashFlowWaterfallAPIView.as_view(), name="dashboard-waterfall"),
]
