"""Web URLs for core calculators hub."""

from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("calculators/", views.calculators_hub_view, name="calculators"),
]
