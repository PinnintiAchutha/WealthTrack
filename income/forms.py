"""Forms for recording income and custom income categories."""

from django import forms

from accounts.models import Account
from transactions.models import IncomeCategory, Transaction
from transactions.services import TransactionService


class IncomeForm(forms.Form):
    """Form for adding or editing an income transaction."""

    account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    income_category = forms.ModelChoiceField(
        queryset=IncomeCategory.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Monthly Salary"}),
    )
    amount = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=0.01,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    transaction_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    source_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Employer / Client"}),
    )
    payment_method = forms.ChoiceField(
        choices=Transaction.PaymentMethod.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    reference_number = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2}),
    )

    def __init__(self, user, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["account"].queryset = Account.objects.filter(user=user, is_active=True)
        self.fields["income_category"].queryset = TransactionService.get_available_income_categories(user)


class IncomeCategoryForm(forms.ModelForm):
    """Form for creating custom income categories."""

    class Meta:
        model = IncomeCategory
        fields = ["name", "income_type", "color"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Consulting"}),
            "income_type": forms.Select(attrs={"class": "form-select"}),
            "color": forms.TextInput(attrs={"class": "form-control form-control-color", "type": "color"}),
        }
