"""Web URLs for investments."""

from django.urls import path

from . import views

app_name = "investments"

urlpatterns = [
    path("", views.investment_list_view, name="list"),
    path("<uuid:pk>/edit/", views.investment_edit_view, name="edit"),
    path("<uuid:pk>/delete/", views.investment_delete_view, name="delete"),
]
