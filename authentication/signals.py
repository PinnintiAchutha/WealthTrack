"""Signal handlers for automatic UserProfile and UserPreference creation."""

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User, UserPreference, UserProfile


@receiver(post_save, sender=User)
def create_user_profile_and_preferences(
    sender: type[User],
    instance: User,
    created: bool,
    **kwargs,
) -> None:
    """Ensure every newly created user gets a profile and default preferences."""
    if created:
        UserProfile.objects.get_or_create(user=instance)
        UserPreference.objects.get_or_create(user=instance)
