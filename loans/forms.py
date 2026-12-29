"""Forms for loan management and loan payments."""

from django import forms

from .models import Loan


class LoanForm(forms.ModelForm):
    """Form for creating and editing a Loan."""

    class Meta:
        model = Loan
        fields = [
            "name",
            "lender",
            "loan_type",
            "principal_amount",
            "outstanding_balance",
            "annual_interest_rate",
            "tenure_months",
            "start_date",
            "next_due_date",
            "notes",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Home Mortgage"}),
            "lender": forms.TextInput(attrs={"class": "form-control", "placeholder": "Bank / Issuer"}),
            "loan_type": forms.Select(attrs={"class": "form-select"}),
            "principal_amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "outstanding_balance": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "annual_interest_rate": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "tenure_months": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "next_due_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }


class LoanPaymentForm(forms.Form):
    """Form for recording a loan payment."""

    loan = forms.ModelChoiceField(
        queryset=Loan.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    amount_paid = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=0.01,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    payment_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    notes = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Monthly EMI"}),
    )

    def __init__(self, user, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["loan"].queryset = Loan.objects.filter(user=user, status=Loan.Status.ACTIVE)
