"""Forms for creating and editing budgets."""

from django import forms

from transactions.services import TransactionService

from .models import Budget


class BudgetForm(forms.ModelForm):
    """Form for Budget CRUD."""

    class Meta:
        model = Budget
        fields = [
            "name",
            "category",
            "period_type",
            "limit_amount",
            "alert_threshold_pct",
            "start_date",
            "end_date",
            "rollover_enabled",
            "is_active",
            "notes",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Monthly Groceries"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "period_type": forms.Select(attrs={"class": "form-select"}),
            "limit_amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "alert_threshold_pct": forms.NumberInput(attrs={"class": "form-control", "min": 10, "max": 100}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "rollover_enabled": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, user, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = TransactionService.get_available_expense_categories(user)
        self.fields["category"].required = False
