"""App configuration for authentication."""

from django.apps import AppConfig


class AuthenticationConfig(AppConfig):
    """Authentication application configuration."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "authentication"
    verbose_name = "Authentication & Users"

    def ready(self) -> None:
        """Import signal handlers when app is ready."""
        import authentication.signals  # noqa: F401
