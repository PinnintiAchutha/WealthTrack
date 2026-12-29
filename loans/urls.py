"""Web URLs for loans."""

from django.urls import path

from . import views

app_name = "loans"

urlpatterns = [
    path("", views.loan_list_view, name="list"),
    path("<uuid:pk>/", views.loan_detail_view, name="detail"),
    path("<uuid:pk>/delete/", views.loan_delete_view, name="delete"),
]
