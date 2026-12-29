"""Forms for financial account management and transfers."""

from django import forms

from core.validators import SUPPORTED_CURRENCIES

from .models import Account


class AccountForm(forms.ModelForm):
    """Form for creating and editing a financial account."""

    class Meta:
        model = Account
        fields = [
            "name",
            "institution",
            "account_number_last4",
            "account_type",
            "currency",
            "balance",
            "credit_limit",
            "interest_rate",
            "include_in_net_worth",
            "color",
            "notes",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Primary Checking"}),
            "institution": forms.TextInput(attrs={"class": "form-control", "placeholder": "Local Bank"}),
            "account_number_last4": forms.TextInput(attrs={"class": "form-control", "maxlength": 4, "placeholder": "1234"}),
            "account_type": forms.Select(attrs={"class": "form-select"}),
            "currency": forms.Select(
                choices=[(c, c) for c in sorted(SUPPORTED_CURRENCIES)],
                attrs={"class": "form-select"},
            ),
            "balance": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "credit_limit": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "interest_rate": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "include_in_net_worth": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "color": forms.TextInput(attrs={"class": "form-control form-control-color", "type": "color"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class AccountTransferForm(forms.Form):
    """Form for transferring funds between user accounts."""

    from_account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    to_account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    amount = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=0.01,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    transfer_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    reference = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Optional reference"}),
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}),
    )

    def __init__(self, user, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        qs = Account.objects.filter(user=user, is_active=True)
        self.fields["from_account"].queryset = qs
        self.fields["to_account"].queryset = qs
