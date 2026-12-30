"""REST API URLs for forecasting."""

from django.urls import path

from .views import CashRunwayAPIView, ForecastAPIView, MonteCarloAPIView

urlpatterns = [
    path("predict/", ForecastAPIView.as_view(), name="forecast-predict"),
    path("monte-carlo/", MonteCarloAPIView.as_view(), name="forecast-monte-carlo"),
    path("cash-runway/", CashRunwayAPIView.as_view(), name="forecast-cash-runway"),
]
