"""Web URLs for savings."""

from django.urls import path

from . import views

app_name = "savings"

urlpatterns = [
    path("", views.savings_list_view, name="list"),
    path("<uuid:pk>/edit/", views.savings_edit_view, name="edit"),
    path("<uuid:pk>/delete/", views.savings_delete_view, name="delete"),
]
