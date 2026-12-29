"""REST API URLs for expense management."""

from django.urls import path

from .views import ExpenseSummaryAPIView

urlpatterns = [
    path("summary/", ExpenseSummaryAPIView.as_view(), name="expense-summary"),
]
