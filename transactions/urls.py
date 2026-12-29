"""Web URLs for transactions, global search, and financial calendar."""

from django.urls import path

from . import views

app_name = "transactions"

urlpatterns = [
    path("search/", views.global_search_view, name="global_search"),
    path("calendar/", views.financial_calendar_view, name="calendar"),
]
