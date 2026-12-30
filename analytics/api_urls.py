"""REST API URLs for analytics."""

from django.urls import path

from .views import AnalyticsAPIView, AnomaliesAPIView, MerchantInsightsAPIView, SeasonalityAPIView

urlpatterns = [
    path("overview/", AnalyticsAPIView.as_view(), name="analytics-overview"),
    path("anomalies/", AnomaliesAPIView.as_view(), name="analytics-anomalies"),
    path("merchants/", MerchantInsightsAPIView.as_view(), name="analytics-merchants"),
    path("seasonality/", SeasonalityAPIView.as_view(), name="analytics-seasonality"),
]
