"""REST API URLs for authentication."""

from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

app_name = "authentication_api"

urlpatterns = [
    path("register/", views.RegisterAPIView.as_view(), name="api_register"),
    path("token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("me/", views.MeAPIView.as_view(), name="api_me"),
    path("change-password/", views.ChangePasswordAPIView.as_view(), name="api_change_password"),
    path("password-reset/", views.LocalPasswordResetRequestAPIView.as_view(), name="api_password_reset"),
    path("password-reset/confirm/", views.LocalPasswordResetConfirmAPIView.as_view(), name="api_password_reset_confirm"),
]
