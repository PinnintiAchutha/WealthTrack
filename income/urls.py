"""Web URLs for income management."""

from django.urls import path

from . import views

app_name = "income"

urlpatterns = [
    path("", views.income_list_view, name="list"),
    path("<uuid:pk>/edit/", views.income_edit_view, name="edit"),
    path("<uuid:pk>/delete/", views.income_delete_view, name="delete"),
]
