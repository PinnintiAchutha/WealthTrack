"""Forms for recurring transactions and subscriptions."""

from django import forms

from accounts.models import Account
from transactions.services import TransactionService

from .models import RecurringTransaction


class RecurringTransactionForm(forms.ModelForm):
    """Form for creating and editing a RecurringTransaction."""

    class Meta:
        model = RecurringTransaction
        fields = [
            "title",
            "account",
            "transaction_type",
            "amount",
            "frequency",
            "income_category",
            "expense_category",
            "merchant_or_source",
            "start_date",
            "next_run_date",
            "end_date",
            "is_subscription",
            "auto_execute",
            "is_active",
            "notes",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Rent / Netflix / Salary"}),
            "account": forms.Select(attrs={"class": "form-select"}),
            "transaction_type": forms.Select(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "frequency": forms.Select(attrs={"class": "form-select"}),
            "income_category": forms.Select(attrs={"class": "form-select"}),
            "expense_category": forms.Select(attrs={"class": "form-select"}),
            "merchant_or_source": forms.TextInput(attrs={"class": "form-control"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "next_run_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "is_subscription": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "auto_execute": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, user, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["account"].queryset = Account.objects.filter(user=user, is_active=True)
        self.fields["income_category"].queryset = TransactionService.get_available_income_categories(user)
        self.fields["expense_category"].queryset = TransactionService.get_available_expense_categories(user)
        self.fields["income_category"].required = False
        self.fields["expense_category"].required = False
