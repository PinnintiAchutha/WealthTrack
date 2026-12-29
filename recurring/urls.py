"""Web URLs for recurring transactions."""

from django.urls import path

from . import views

app_name = "recurring"

urlpatterns = [
    path("", views.recurring_list_view, name="list"),
    path("<uuid:pk>/execute/", views.recurring_execute_now_view, name="execute"),
    path("<uuid:pk>/delete/", views.recurring_delete_view, name="delete"),
]
