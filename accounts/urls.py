"""Web URLs for accounts."""

from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.account_list_view, name="list"),
    path("<uuid:pk>/edit/", views.account_edit_view, name="edit"),
    path("<uuid:pk>/delete/", views.account_delete_view, name="delete"),
]
