"""Management command to seed realistic local demo data for WealthTrack."""

from datetime import date, timedelta
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Account
from accounts.services import AccountService
from authentication.models import User
from budgets.models import Budget
from investments.models import Investment
from loans.models import Loan
from loans.services import LoanService
from recurring.models import RecurringTransaction
from savings.models import SavingsGoal
from transactions.models import ExpenseCategory, IncomeCategory, Transaction
from transactions.services import TransactionService


class Command(BaseCommand):
    """Populate local database with realistic multi-month personal finance data."""

    help = "Seed local demo user and 6 months of realistic financial records."

    def handle(self, *args, **options) -> None:
        call_command("seed_categories")

        user, created = User.objects.get_or_create(
            email="demo@wealthtrack.local",
            defaults={"username": "demo_user", "role": User.Role.ADMIN, "is_staff": True},
        )
        if created:
            user.set_password("WealthTrack@2026")
            user.save()
            user.profile.full_name = "Alex Morgan"
            user.profile.occupation = "Senior Software Engineer"
            user.profile.monthly_income_target = Decimal("8500.00")
            user.profile.save()

        if Account.objects.filter(user=user).exists():
            self.stdout.write(self.style.WARNING("Demo data already exists for demo@wealthtrack.local."))
            return

        checking = AccountService.create_account(
            user, name="Primary Checking", institution="Local Credit Union",
            account_type=Account.AccountType.CHECKING, balance=Decimal("12500.00"),
        )
        savings_acc = AccountService.create_account(
            user, name="High-Yield Savings", institution="Local Credit Union",
            account_type=Account.AccountType.SAVINGS, balance=Decimal("24000.00"),
        )
        card = AccountService.create_account(
            user, name="Rewards Credit Card", institution="Metro Bank",
            account_type=Account.AccountType.CREDIT_CARD, balance=Decimal("-850.00"),
            credit_limit=Decimal("10000.00"),
        )

        salary_cat = IncomeCategory.objects.filter(name="Salary").first()
        freelance_cat = IncomeCategory.objects.filter(name="Freelance").first()
        rent_cat = ExpenseCategory.objects.filter(name="Housing & Rent").first()
        grocery_cat = ExpenseCategory.objects.filter(name="Groceries").first()
        dining_cat = ExpenseCategory.objects.filter(name="Dining Out").first()
        util_cat = ExpenseCategory.objects.filter(name="Utilities & Internet").first()

        today = timezone.localdate()
        for m_offset in range(6, 0, -1):
            ref = today - relativedelta(months=m_offset)
            d1 = ref.replace(day=1)
            TransactionService.record_transaction(
                user, checking, Transaction.TransactionType.INCOME, Decimal("7800.00"),
                "Monthly Salary", d1, income_category=salary_cat, source_name="TechCorp"
            )
            TransactionService.record_transaction(
                user, checking, Transaction.TransactionType.INCOME, Decimal("950.00"),
                "Advisory Consulting", ref.replace(day=15), income_category=freelance_cat, source_name="Client"
            )
            TransactionService.record_transaction(
                user, checking, Transaction.TransactionType.EXPENSE, Decimal("1850.00"),
                "Apartment Rent", ref.replace(day=2), expense_category=rent_cat, merchant="Oakwood Properties"
            )
            TransactionService.record_transaction(
                user, card, Transaction.TransactionType.EXPENSE, Decimal("540.00"),
                "Monthly Groceries", ref.replace(day=8), expense_category=grocery_cat, merchant="FreshMart"
            )
            TransactionService.record_transaction(
                user, card, Transaction.TransactionType.EXPENSE, Decimal("210.00"),
                "Utilities & Fiber", ref.replace(day=12), expense_category=util_cat, merchant="City Power"
            )
            TransactionService.record_transaction(
                user, card, Transaction.TransactionType.EXPENSE, Decimal("180.00"),
                "Weekend Dining", ref.replace(day=18), expense_category=dining_cat, merchant="Bistro Local"
            )

        Budget.objects.create(user=user, name="Groceries Budget", category=grocery_cat, limit_amount=Decimal("650.00"))
        Budget.objects.create(user=user, name="Dining Out Budget", category=dining_cat, limit_amount=Decimal("250.00"))

        SavingsGoal.objects.create(
            user=user, name="6-Month Emergency Fund", goal_type=SavingsGoal.GoalType.EMERGENCY_FUND,
            linked_account=savings_acc, target_amount=Decimal("25000.00"), current_amount=Decimal("18000.00"),
        )
        SavingsGoal.objects.create(
            user=user, name="Home Down Payment", goal_type=SavingsGoal.GoalType.HOME,
            target_amount=Decimal("60000.00"), current_amount=Decimal("22000.00"),
        )

        Investment.objects.create(
            user=user, name="S&P 500 Index Fund", symbol_or_code="SP500",
            asset_class=Investment.AssetClass.MUTUAL_FUND, quantity=Decimal("120"),
            average_buy_price=Decimal("410.00"), current_manual_price=Decimal("455.00"),
        )
        Investment.objects.create(
            user=user, name="Physical Gold Reserve", symbol_or_code="GOLD",
            asset_class=Investment.AssetClass.GOLD, quantity=Decimal("50"),
            average_buy_price=Decimal("65.00"), current_manual_price=Decimal("74.00"),
        )

        emi = LoanService.calculate_emi(Decimal("25000.00"), Decimal("6.50"), 48)
        Loan.objects.create(
            user=user, name="Auto Loan", lender="Credit Union", loan_type=Loan.LoanType.AUTO,
            principal_amount=Decimal("25000.00"), outstanding_balance=Decimal("18400.00"),
            annual_interest_rate=Decimal("6.50"), tenure_months=48, emi_amount=emi,
            next_due_date=today + timedelta(days=5),
        )

        RecurringTransaction.objects.create(
            user=user, account=card, title="Cloud Storage Subscription",
            transaction_type=Transaction.TransactionType.EXPENSE, amount=Decimal("14.99"),
            frequency=RecurringTransaction.Frequency.MONTHLY, expense_category=util_cat,
            is_subscription=True, next_run_date=today + timedelta(days=3),
        )

        self.stdout.write(self.style.SUCCESS("Seeded WealthTrack demo data (demo@wealthtrack.local / WealthTrack@2026)."))
