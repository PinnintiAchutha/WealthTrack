"""Web URLs for budgets."""

from django.urls import path

from . import views

app_name = "budgets"

urlpatterns = [
    path("", views.budget_list_view, name="list"),
    path("<uuid:pk>/edit/", views.budget_edit_view, name="edit"),
    path("<uuid:pk>/delete/", views.budget_delete_view, name="delete"),
    path("alerts/<uuid:pk>/ack/", views.acknowledge_budget_alert_view, name="ack_alert"),
]
