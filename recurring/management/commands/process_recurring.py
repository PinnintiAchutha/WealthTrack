"""Management command to process all due recurring transactions."""

from django.core.management.base import BaseCommand

from recurring.services import RecurringService


class Command(BaseCommand):
    """Execute all due recurring transactions across all active users."""

    help = "Process due recurring transactions."

    def handle(self, *args, **options) -> None:
        count = RecurringService.execute_due_transactions()
        self.stdout.write(self.style.SUCCESS(f"Executed {count} due recurring transaction(s)."))
