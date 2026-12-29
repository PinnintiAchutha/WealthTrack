"""Forms for recording expenses and custom expense categories."""

from django import forms

from accounts.models import Account
from transactions.models import ExpenseCategory, Transaction
from transactions.services import TransactionService


class ExpenseForm(forms.Form):
    """Form for adding or editing an expense transaction."""

    account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    expense_category = forms.ModelChoiceField(
        queryset=ExpenseCategory.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Weekly Groceries"}),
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
    merchant = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Merchant / Store"}),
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
        self.fields["expense_category"].queryset = TransactionService.get_available_expense_categories(user)


class ExpenseCategoryForm(forms.ModelForm):
    """Form for creating custom expense categories."""

    class Meta:
        model = ExpenseCategory
        fields = ["name", "is_essential", "color"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Pet Care"}),
            "is_essential": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "color": forms.TextInput(attrs={"class": "form-control form-control-color", "type": "color"}),
        }
