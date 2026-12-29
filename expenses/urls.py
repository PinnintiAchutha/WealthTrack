"""Web URLs for expense management."""

from django.urls import path

from . import views

app_name = "expenses"

urlpatterns = [
    path("", views.expense_list_view, name="list"),
    path("<uuid:pk>/edit/", views.expense_edit_view, name="edit"),
    path("<uuid:pk>/delete/", views.expense_delete_view, name="delete"),
]
