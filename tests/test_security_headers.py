"""Unit and integration tests for security headers, password analyzer, and masking."""

import pytest
from django.urls import reverse

from core.security import PasswordStrengthAnalyzer, anonymize_ip_address, mask_sensitive_identifier


@pytest.mark.security
@pytest.mark.parametrize("password,min_score", [
    ("123", 0),
    ("password123", 0),
    ("WealthTrack2026", 1),
    ("S3cur3F1nance2026", 2),
    ("Tr@ckMyW3alth!2026#Secure", 4),
])
def test_password_strength_analyzer(password, min_score):
    result = PasswordStrengthAnalyzer.evaluate(password)
    assert result["score"] >= min_score
    assert "entropy_bits" in result


@pytest.mark.security
@pytest.mark.parametrize("raw,tail,expected", [
    ("1234567890", 4, "******7890"),
    ("99", 4, "**"),
    ("", 4, ""),
])
def test_mask_sensitive_identifier(raw, tail, expected):
    assert mask_sensitive_identifier(raw, tail) == expected


@pytest.mark.security
def test_anonymize_ip_address():
    h1 = anonymize_ip_address("192.168.1.10")
    h2 = anonymize_ip_address("192.168.1.10")
    assert h1 == h2
    assert len(h1) == 16
    assert anonymize_ip_address(None) == "unknown"


@pytest.mark.security
def test_authenticated_responses_include_security_headers(web_client):
    resp = web_client.get(reverse("dashboard:index"))
    assert resp.status_code == 200
    assert resp["X-Content-Type-Options"] == "nosniff"
    assert "no-store" in resp["Cache-Control"]
    assert resp["Referrer-Policy"] == "strict-origin-when-cross-origin"
