"""Management command to seed default system income and expense categories."""

from django.core.management.base import BaseCommand

from transactions.models import ExpenseCategory, IncomeCategory

DEFAULT_INCOME_CATEGORIES = [
    ("Salary", IncomeCategory.IncomeStreamType.SALARY, "bi-briefcase", "#16a34a"),
    ("Freelance", IncomeCategory.IncomeStreamType.FREELANCE, "bi-laptop", "#0d9488"),
    ("Business", IncomeCategory.IncomeStreamType.BUSINESS, "bi-building", "#2563eb"),
    ("Rental Income", IncomeCategory.IncomeStreamType.RENTAL, "bi-house-door", "#7c3aed"),
    ("Dividends & Interest", IncomeCategory.IncomeStreamType.DIVIDEND, "bi-graph-up-arrow", "#0284c7"),
    ("Other Income", IncomeCategory.IncomeStreamType.OTHER, "bi-cash-stack", "#65a30d"),
]

DEFAULT_EXPENSE_CATEGORIES = [
    ("Housing & Rent", "bi-house", "#dc2626", True),
    ("Groceries", "bi-cart", "#ea580c", True),
    ("Utilities & Internet", "bi-lightning", "#d97706", True),
    ("Transportation", "bi-car-front", "#ca8a04", True),
    ("Healthcare & Insurance", "bi-heart-pulse", "#0891b2", True),
    ("Dining Out", "bi-cup-hot", "#db2777", False),
    ("Entertainment & Media", "bi-film", "#9333ea", False),
    ("Shopping & Apparel", "bi-bag", "#4f46e5", False),
    ("Education & Learning", "bi-book", "#2563eb", True),
    ("Travel & Vacation", "bi-airplane", "#0d9488", False),
    ("Subscriptions", "bi-repeat", "#6366f1", False),
    ("Miscellaneous", "bi-three-dots", "#64748b", False),
]


class Command(BaseCommand):
    """Seed default system income and expense categories."""

    help = "Seed default system income and expense categories idempotently."

    def handle(self, *args, **options) -> None:
        created_inc = 0
        for name, inc_type, icon, color in DEFAULT_INCOME_CATEGORIES:
            _, created = IncomeCategory.objects.get_or_create(
                user=None,
                name=name,
                defaults={"income_type": inc_type, "icon": icon, "color": color, "is_system": True},
            )
            if created:
                created_inc += 1

        created_exp = 0
        for name, icon, color, is_essential in DEFAULT_EXPENSE_CATEGORIES:
            _, created = ExpenseCategory.objects.get_or_create(
                user=None,
                name=name,
                defaults={"icon": icon, "color": color, "is_essential": is_essential, "is_system": True},
            )
            if created:
                created_exp += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {created_inc} income categories and {created_exp} expense categories."
            )
        )
