"""Web URLs for reports and import/export."""

from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.reports_view, name="index"),
    path("export/csv/", views.export_csv_view, name="export_csv"),
    path("export/xlsx/", views.export_xlsx_view, name="export_xlsx"),
    path("export/pdf/", views.export_pdf_view, name="export_pdf"),
    path("export/backup/", views.export_backup_view, name="export_backup"),
]
