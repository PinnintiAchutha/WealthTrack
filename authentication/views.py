"""Web and REST API views for authentication and user management."""

from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from core.exceptions import WealthTrackError

from .forms import (
    ChangePasswordForm,
    LocalPasswordResetConfirmForm,
    LocalPasswordResetRequestForm,
    LoginForm,
    RegistrationForm,
    UserPreferenceForm,
    UserProfileForm,
)
from .serializers import (
    ChangePasswordSerializer,
    LocalPasswordResetConfirmSerializer,
    LocalPasswordResetRequestSerializer,
    RegisterSerializer,
    UserPreferenceSerializer,
    UserProfileSerializer,
    UserSerializer,
)
from .services import AuthService


def _get_client_ip(request: HttpRequest) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def landing_view(request: HttpRequest) -> HttpResponse:
    """Public landing page for WealthTrack."""
    if request.user.is_authenticated:
        return redirect("dashboard:index")
    return render(request, "landing.html")


def register_view(request: HttpRequest) -> HttpResponse:
    """User registration web view."""
    if request.user.is_authenticated:
        return redirect("dashboard:index")

    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            user = AuthService.register_user(
                email=form.cleaned_data["email"],
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password"],
                full_name=form.cleaned_data.get("full_name", ""),
                default_currency=form.cleaned_data.get("default_currency", "USD"),
            )
            login(request, user)
            messages.success(request, "Welcome to WealthTrack! Your account has been created.")
            return redirect("dashboard:index")
        except (WealthTrackError, ValidationError) as exc:
            msg = exc.message if isinstance(exc, WealthTrackError) else " ".join(exc.messages)
            messages.error(request, msg)

    return render(request, "authentication/register.html", {"form": form})


def login_view(request: HttpRequest) -> HttpResponse:
    """User login web view."""
    if request.user.is_authenticated:
        return redirect("dashboard:index")

    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            user = AuthService.authenticate_user(
                email=form.cleaned_data["email"],
                password=form.cleaned_data["password"],
                ip_address=_get_client_ip(request),
            )
            login(request, user)
            if not form.cleaned_data.get("remember_me"):
                request.session.set_expiry(0)
            messages.success(request, f"Welcome back, {user.profile.display_name}!")
            next_url = request.GET.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect("dashboard:index")
        except WealthTrackError as exc:
            messages.error(request, exc.message)

    return render(request, "authentication/login.html", {"form": form})


@login_required
def logout_view(request: HttpRequest) -> HttpResponse:
    """Log out the current user."""
    logout(request)
    messages.info(request, "You have been signed out securely.")
    return redirect("authentication:login")


def password_reset_request_view(request: HttpRequest) -> HttpResponse:
    """Local development password reset request view."""
    form = LocalPasswordResetRequestForm(request.POST or None)
    generated_token = None
    if request.method == "POST" and form.is_valid():
        token_obj = AuthService.request_local_password_reset(form.cleaned_data["email"])
        if token_obj:
            generated_token = token_obj.token
        messages.info(
            request,
            "If an active account matches that email, a local development reset token has been generated below.",
        )
    return render(
        request,
        "authentication/password_reset_request.html",
        {"form": form, "generated_token": generated_token},
    )


def password_reset_confirm_view(request: HttpRequest) -> HttpResponse:
    """Confirm local password reset with token."""
    initial = {"token": request.GET.get("token", "")}
    form = LocalPasswordResetConfirmForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            AuthService.confirm_local_password_reset(
                token_str=form.cleaned_data["token"],
                new_password=form.cleaned_data["new_password"],
            )
            messages.success(request, "Your password has been reset. You may now sign in.")
            return redirect("authentication:login")
        except (WealthTrackError, ValidationError) as exc:
            msg = exc.message if isinstance(exc, WealthTrackError) else " ".join(exc.messages)
            messages.error(request, msg)
    return render(request, "authentication/password_reset_confirm.html", {"form": form})


@login_required
def profile_settings_view(request: HttpRequest) -> HttpResponse:
    """Profile, preferences, and password management page."""
    profile_form = UserProfileForm(instance=request.user.profile)
    pref_form = UserPreferenceForm(instance=request.user.preferences)
    password_form = ChangePasswordForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_profile":
            profile_form = UserProfileForm(request.POST, instance=request.user.profile)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profile updated successfully.")
                return redirect("authentication:profile_settings")
        elif action == "update_preferences":
            pref_form = UserPreferenceForm(request.POST, instance=request.user.preferences)
            if pref_form.is_valid():
                pref_form.save()
                messages.success(request, "Preferences updated successfully.")
                return redirect("authentication:profile_settings")
        elif action == "change_password":
            password_form = ChangePasswordForm(request.POST)
            if password_form.is_valid():
                try:
                    AuthService.change_password(
                        request.user,
                        password_form.cleaned_data["current_password"],
                        password_form.cleaned_data["new_password"],
                    )
                    update_session_auth_hash(request, request.user)
                    messages.success(request, "Password changed successfully.")
                    return redirect("authentication:profile_settings")
                except WealthTrackError as exc:
                    messages.error(request, exc.message)

    return render(
        request,
        "authentication/profile_settings.html",
        {
            "profile_form": profile_form,
            "pref_form": pref_form,
            "password_form": password_form,
        },
    )


@login_required
@require_POST
def toggle_theme_view(request: HttpRequest) -> HttpResponse:
    """Toggle between light and dark mode for the current user."""
    prefs = request.user.preferences
    prefs.theme = "dark" if prefs.theme == "light" else "light"
    prefs.save(update_fields=["theme", "updated_at"])
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"theme": prefs.theme})
    return redirect(request.META.get("HTTP_REFERER", "dashboard:index"))


class RegisterAPIView(APIView):
    """API endpoint for registering a new user."""

    permission_classes = [permissions.AllowAny]

    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = AuthService.register_user(**serializer.validated_data)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class MeAPIView(APIView):
    """API endpoint to retrieve or update the authenticated user's profile and preferences."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(UserSerializer(request.user).data)

    def patch(self, request: Request) -> Response:
        if "profile" in request.data:
            p_ser = UserProfileSerializer(request.user.profile, data=request.data["profile"], partial=True)
            p_ser.is_valid(raise_exception=True)
            p_ser.save()
        if "preferences" in request.data:
            pref_ser = UserPreferenceSerializer(
                request.user.preferences, data=request.data["preferences"], partial=True
            )
            pref_ser.is_valid(raise_exception=True)
            pref_ser.save()
        return Response(UserSerializer(request.user).data)


class ChangePasswordAPIView(APIView):
    """API endpoint to change password."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AuthService.change_password(
            request.user,
            serializer.validated_data["current_password"],
            serializer.validated_data["new_password"],
        )
        return Response({"detail": "Password updated successfully."})


class LocalPasswordResetRequestAPIView(APIView):
    """API endpoint to request a local password reset token."""

    permission_classes = [permissions.AllowAny]

    def post(self, request: Request) -> Response:
        serializer = LocalPasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = AuthService.request_local_password_reset(serializer.validated_data["email"])
        return Response(
            {
                "detail": "Local password reset token generated if account exists.",
                "token": token_obj.token if token_obj else None,
            }
        )


class LocalPasswordResetConfirmAPIView(APIView):
    """API endpoint to confirm a local password reset."""

    permission_classes = [permissions.AllowAny]

    def post(self, request: Request) -> Response:
        serializer = LocalPasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AuthService.confirm_local_password_reset(
            serializer.validated_data["token"],
            serializer.validated_data["new_password"],
        )
        return Response({"detail": "Password reset successful."})
