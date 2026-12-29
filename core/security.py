"""Security hardening utilities and HTTP security headers middleware."""

import hashlib
import math
import re
from typing import Callable

from django.http import HttpRequest, HttpResponse
from django.utils.deprecation import MiddlewareMixin


class SecurityHeadersMiddleware(MiddlewareMixin):
    """Attach defense-in-depth HTTP security headers to every response."""

    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault(
            "Permissions-Policy",
            "geolocation=(), microphone=(), camera=(), payment=()",
        )
        # Prevent browser caching of sensitive authenticated financial pages
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and not request.path.startswith("/static/"):
            response.setdefault("Cache-Control", "no-store, no-cache, must-revalidate, private")
            response.setdefault("Pragma", "no-cache")
        return response


class PasswordStrengthAnalyzer:
    """Offline password entropy and policy evaluator."""

    COMMON_PATTERNS = ("password", "123456", "qwerty", "admin", "wealthtrack", "letmein")

    @classmethod
    def evaluate(cls, password: str) -> dict[str, object]:
        """Return entropy bits, strength label, and actionable feedback."""
        if not password:
            return {"score": 0, "entropy_bits": 0.0, "strength": "Very Weak", "feedback": ["Password is required."]}

        pool = 0
        if re.search(r"[a-z]", password):
            pool += 26
        if re.search(r"[A-Z]", password):
            pool += 26
        if re.search(r"\d", password):
            pool += 10
        if re.search(r"[^a-zA-Z0-9]", password):
            pool += 32

        entropy = round(len(password) * math.log2(max(pool, 1)), 1)
        feedback: list[str] = []
        if len(password) < 12:
            feedback.append("Use at least 12 characters for stronger protection.")
        if not re.search(r"[A-Z]", password):
            feedback.append("Include at least one uppercase letter.")
        if not re.search(r"\d", password):
            feedback.append("Include at least one digit.")
        if not re.search(r"[^a-zA-Z0-9]", password):
            feedback.append("Include at least one special character.")
        if any(pat in password.lower() for pat in cls.COMMON_PATTERNS):
            feedback.append("Avoid common words or predictable patterns.")
            entropy = min(entropy, 25.0)

        if entropy >= 75:
            strength, score = "Very Strong", 4
        elif entropy >= 55:
            strength, score = "Strong", 3
        elif entropy >= 40:
            strength, score = "Moderate", 2
        elif entropy >= 25:
            strength, score = "Weak", 1
        else:
            strength, score = "Very Weak", 0

        return {
            "score": score,
            "entropy_bits": entropy,
            "strength": strength,
            "feedback": feedback,
        }


def mask_sensitive_identifier(value: str, visible_tail: int = 4) -> str:
    """Mask account numbers or tokens while preserving the last N characters."""
    if not value:
        return ""
    if len(value) <= visible_tail:
        return "*" * len(value)
    return ("*" * (len(value) - visible_tail)) + value[-visible_tail:]


def anonymize_ip_address(ip: str | None) -> str:
    """Return a deterministic, non-reversible SHA-256 prefix for privacy-safe logs."""
    if not ip:
        return "unknown"
    return hashlib.sha256(ip.encode("utf-8")).hexdigest()[:16]
