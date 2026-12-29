"""Web URLs for administration."""

from django.urls import path

from . import views

app_name = "administration"

urlpatterns = [
    path("", views.admin_dashboard_view, name="dashboard"),
    path("users/<uuid:pk>/toggle-active/", views.toggle_user_active_view, name="toggle_user_active"),
    path("users/<uuid:pk>/role/", views.update_user_role_view, name="update_user_role"),
]
