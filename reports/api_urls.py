"""REST API URLs for reports."""

from django.urls import path

from .views import CustomReportAPIView, ImportCSVAPIView, TaxSummaryAPIView

urlpatterns = [
    path("import-csv/", ImportCSVAPIView.as_view(), name="api-import-csv"),
    path("custom/", CustomReportAPIView.as_view(), name="api-custom-report"),
    path("tax-summary/", TaxSummaryAPIView.as_view(), name="api-tax-summary"),
]
