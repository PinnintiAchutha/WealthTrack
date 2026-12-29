"""REST API URLs for forecasting."""

from django.urls import path

from .views import ForecastAPIView

urlpatterns = [
    path("predict/", ForecastAPIView.as_view(), name="forecast-predict"),
]
