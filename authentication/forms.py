"""Django forms for authentication and profile settings."""

from django import forms

from core.validators import SUPPORTED_CURRENCIES

from .models import UserPreference, UserProfile


class RegistrationForm(forms.Form):
    """User registration form."""

    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "johndoe"}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
    )
    full_name = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "John Doe"}),
    )
    default_currency = forms.ChoiceField(
        choices=[(c, c) for c in sorted(SUPPORTED_CURRENCIES)],
        initial="USD",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Minimum 8 characters"}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Repeat password"}),
    )

    def clean(self) -> dict:
        cleaned = super().clean()
        if cleaned.get("password") != cleaned.get("confirm_password"):
            self.add_error("confirm_password", "Passwords do not match.")
        return cleaned


class LoginForm(forms.Form):
    """User login form."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Enter password"}),
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )


class LocalPasswordResetRequestForm(forms.Form):
    """Request a local password reset token."""

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@example.com"}),
    )


class LocalPasswordResetConfirmForm(forms.Form):
    """Confirm password reset with token and new password."""

    token = forms.CharField(
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Paste reset token"}),
    )
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "New password"}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Confirm new password"}),
    )

    def clean(self) -> dict:
        cleaned = super().clean()
        if cleaned.get("new_password") != cleaned.get("confirm_password"):
            self.add_error("confirm_password", "Passwords do not match.")
        return cleaned


class UserProfileForm(forms.ModelForm):
    """Form for editing user profile details."""

    class Meta:
        model = UserProfile
        fields = [
            "full_name",
            "phone_number",
            "date_of_birth",
            "occupation",
            "monthly_income_target",
            "country",
            "city",
            "risk_tolerance",
            "bio",
        ]
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "date_of_birth": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "occupation": forms.TextInput(attrs={"class": "form-control"}),
            "monthly_income_target": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "country": forms.TextInput(attrs={"class": "form-control"}),
            "city": forms.TextInput(attrs={"class": "form-control"}),
            "risk_tolerance": forms.Select(attrs={"class": "form-select"}),
            "bio": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
        }


class UserPreferenceForm(forms.ModelForm):
    """Form for editing user UI and notification preferences."""

    class Meta:
        model = UserPreference
        fields = [
            "theme",
            "default_currency",
            "date_format",
            "fiscal_month_start_day",
            "budget_alert_threshold_pct",
            "in_app_notifications",
            "compact_tables",
            "show_forecast_estimates",
        ]
        widgets = {
            "theme": forms.Select(attrs={"class": "form-select"}),
            "default_currency": forms.Select(
                choices=[(c, c) for c in sorted(SUPPORTED_CURRENCIES)],
                attrs={"class": "form-select"},
            ),
            "date_format": forms.Select(
                choices=[
                    ("%Y-%m-%d", "YYYY-MM-DD"),
                    ("%d/%m/%Y", "DD/MM/YYYY"),
                    ("%m/%d/%Y", "MM/DD/YYYY"),
                ],
                attrs={"class": "form-select"},
            ),
            "fiscal_month_start_day": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 28}),
            "budget_alert_threshold_pct": forms.NumberInput(attrs={"class": "form-control", "min": 10, "max": 100}),
            "in_app_notifications": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "compact_tables": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "show_forecast_estimates": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class ChangePasswordForm(forms.Form):
    """Form for changing password while authenticated."""

    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    new_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
    )

    def clean(self) -> dict:
        cleaned = super().clean()
        if cleaned.get("new_password") != cleaned.get("confirm_password"):
            self.add_error("confirm_password", "New passwords do not match.")
        return cleaned
