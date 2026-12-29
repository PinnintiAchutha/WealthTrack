"""Global template context processors for WealthTrack UI."""

import logging
from typing import Any

from django.db import DatabaseError
from django.http import HttpRequest

logger = logging.getLogger("wealthtrack")


def global_ui_context(request: HttpRequest) -> dict[str, Any]:
    """Inject theme, currency, and unread notification count into templates."""
    theme = "light"
    currency = "USD"
    unread_notifications = 0

    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        prefs = getattr(user, "preferences", None)
        if prefs is not None:
            theme = prefs.theme
            currency = prefs.default_currency
        try:
            unread_notifications = user.notifications.filter(is_read=False).count()
        except DatabaseError as exc:
            logger.debug("Unable to fetch unread notification count: %s", exc)
            unread_notifications = 0

    return {
        "ui_theme": theme,
        "ui_currency": currency,
        "unread_notifications_count": unread_notifications,
        "app_name": "WealthTrack",
        "app_version": "1.0.0",
    }
