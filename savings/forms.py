"""Forms for savings goals and contributions."""

from django import forms

from accounts.models import Account

from .models import SavingsGoal


class SavingsGoalForm(forms.ModelForm):
    """Form for creating and editing a SavingsGoal."""

    class Meta:
        model = SavingsGoal
        fields = [
            "name",
            "goal_type",
            "linked_account",
            "target_amount",
            "current_amount",
            "monthly_contribution_target",
            "target_date",
            "priority",
            "status",
            "notes",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "6-Month Emergency Fund"}),
            "goal_type": forms.Select(attrs={"class": "form-select"}),
            "linked_account": forms.Select(attrs={"class": "form-select"}),
            "target_amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "current_amount": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "monthly_contribution_target": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "target_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "priority": forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 5}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "notes": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, user, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["linked_account"].queryset = Account.objects.filter(user=user, is_active=True)
        self.fields["linked_account"].required = False


class SavingsContributionForm(forms.Form):
    """Form for adding a contribution to a savings goal."""

    goal = forms.ModelChoiceField(
        queryset=SavingsGoal.objects.none(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    amount = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=0.01,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
    )
    contribution_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
    )
    notes = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Monthly transfer"}),
    )

    def __init__(self, user, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.fields["goal"].queryset = SavingsGoal.objects.filter(user=user)
