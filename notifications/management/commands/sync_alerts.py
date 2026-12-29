"""Management command to evaluate alert rules for all active users."""

from django.core.management.base import BaseCommand

from authentication.models import User
from notifications.services import NotificationService


class Command(BaseCommand):
    """Evaluate budget, recurring, loan, and savings alerts for all active users."""

    help = "Sync in-app notifications for all active users."

    def handle(self, *args, **options) -> None:
        total_created = 0
        users = User.objects.filter(is_active=True).select_related("preferences")
        for user in users:
            total_created += NotificationService.sync_user_notifications(user)
        self.stdout.write(self.style.SUCCESS(f"Synced notifications: {total_created} created."))
