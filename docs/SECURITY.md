# Security Architecture & Controls — WealthTrack

WealthTrack is designed for local-first personal finance management with defense-in-depth across authentication, HTTP transport, data privacy, and auditability.

---

## 1. Zero External API Key Guarantee
- WealthTrack does **not** require or transmit data to OpenAI, Gemini, Plaid, Yodlee, or any external financial data provider.
- All analytics, forecasting, and reporting execute locally against the user's SQLite or PostgreSQL database.

## 2. Authentication & Session Security
- **Password Hashing**: Django's built-in PBKDF2-SHA256 / Argon2 password hashers.
- **Password Strength Validation**: `core.security.PasswordStrengthAnalyzer` enforces minimum length, character class diversity, and entropy checks.
- **Session Audit**: `authentication/session_service.py` tracks active session metadata and supports invalidating stale sessions.
- **Local Password Reset**: Uses Django's console/local development email workflow without external SMTP credentials.

## 3. HTTP Security Headers (`core/security.py`)
`SecurityHeadersMiddleware` injects hardening headers on every response:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: same-origin`
- `Permissions-Policy: geolocation=(), microphone=(), camera=()`
- `Content-Security-Policy` restricting script/style/connect origins to `'self'` and approved local assets.

## 4. Data Privacy & Audit Trail
- **PII Masking**: `mask_sensitive_identifier()` redacts account numbers and identifiers before display or logging.
- **IP Anonymization**: `anonymize_ip_address()` zeroes the host octets of IPv4/IPv6 addresses in audit logs.
- **Audit Logging**: `audit/middleware.py` records security-relevant user actions with graceful `DatabaseError` handling and structured logging.
- **Tenant Isolation**: Every ViewSet and web view scopes queries strictly to `request.user`.
