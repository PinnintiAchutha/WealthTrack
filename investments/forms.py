"""Forms for investment holdings and transactions."""

from django import forms

from .models import Investment, InvestmentTransaction


class InvestmentForm(forms.ModelForm):
    """Form for creating and editing an Investment holding."""

    class Meta:
        model = Investment
        fields = [
            "name",
            "symbol_or_code",
            "asset_class",
            "quantity",
            "average_buy_price",
            "current_manual_price",
            "interest_rate",
            "maturity_date",
            "notes",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Index Fund / Gold ETF / FD"}),
            "symbol_or_code": forms.TextInput(attrs={"class": "form-control", "placeholder": "Optional ticker/code"}),
            "asset_class": forms.Select(attrs={"class": "form-select"}),
            "quantity": forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
            "average_buy_price": forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
            "current_manual_price": forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
            "interest_rate": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "maturity_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class InvestmentTransactionForm(forms.Form):
    """Form for recording an investment buy/sell/dividend/interest transaction."""

    investment = forms.ModelChoiceField(
        queryset=Investment.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    action_type = forms.ChoiceField(
        choices=InvestmentTransaction.ActionType.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    quantity = forms.DecimalField(
        max_digits=16,
        decimal_places=4,
        min_value=0,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
    )
    price_per_unit = forms.DecimalField(
        max_digits=15,
        decimal_places=4,
        min_value=0.0001,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.0001"}),
    )
    fees = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=0,
        initial=0,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    transaction_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    notes = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    def __init__(self, user, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["investment"].queryset = Investment.objects.filter(user=user)
