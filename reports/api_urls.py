"""REST API URLs for reports."""

from django.urls import path

from .views import ImportCSVAPIView

urlpatterns = [
    path("import-csv/", ImportCSVAPIView.as_view(), name="api-import-csv"),
]
