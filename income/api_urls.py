"""REST API URLs for income management."""

from django.urls import path

from .views import IncomeSummaryAPIView

urlpatterns = [
    path("summary/", IncomeSummaryAPIView.as_view(), name="income-summary"),
]
