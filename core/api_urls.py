"""REST API URLs for core financial calculators."""

from django.urls import path

from .views import CompoundInterestAPIView, NetWorthProjectionAPIView, TaxEstimateAPIView

urlpatterns = [
    path("compound-interest/", CompoundInterestAPIView.as_view(), name="api-compound-interest"),
    path("tax-estimate/", TaxEstimateAPIView.as_view(), name="api-tax-estimate"),
    path("net-worth-projection/", NetWorthProjectionAPIView.as_view(), name="api-net-worth-projection"),
]
