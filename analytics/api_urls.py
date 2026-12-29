"""REST API URLs for analytics."""

from django.urls import path

from .views import AnalyticsAPIView

urlpatterns = [
    path("overview/", AnalyticsAPIView.as_view(), name="analytics-overview"),
]
