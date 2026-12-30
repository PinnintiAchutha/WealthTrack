# Architecture Decision Records (ADRs) — WealthTrack

This document records the key architectural decisions made during the design and evolution of **WealthTrack**.

---

## ADR-001: Zero-API-Key Local-First Financial Processing
- **Status**: Accepted
- **Context**: Personal finance platforms often leak sensitive transaction, income, and net-worth data to third-party aggregators or LLM APIs, and break when external API keys expire or incur subscription fees.
- **Decision**: All WealthTrack computations, categorization, forecasting, tax estimation, currency conversion, and reporting run **100% locally** using Python, Django ORM, Pandas, NumPy, and Scikit-learn. Zero external API keys or paid services are required.
- **Consequences**: Complete data privacy, deterministic offline testability, and zero runtime external dependencies. Market valuations for investments are explicitly entered manually by the user.

---

## ADR-002: Modular Django App Boundaries
- **Status**: Accepted
- **Context**: A monolithic `finance` app becomes difficult to maintain, test, and reason about as domain logic grows across banking, budgeting, lending, investing, and analytics.
- **Decision**: Decompose the platform into 18 focused Django apps (`core`, `authentication`, `accounts`, `audit`, `transactions`, `income`, `expenses`, `budgets`, `savings`, `investments`, `loans`, `recurring`, `dashboard`, `analytics`, `forecasting`, `reports`, `notifications`, `administration`), each with isolated `models.py`, `services.py`/domain engines, `views.py`, `serializers.py`, and `urls.py`/`api_urls.py`.
- **Consequences**: Clear separation of concerns, independent unit/API testability, and clean extension points for new financial engines.

---

## ADR-003: Fixed-Point `Decimal` Precision for Monetary Arithmetic
- **Status**: Accepted
- **Context**: Binary floating-point (`float`) arithmetic introduces rounding drift (e.g., `0.1 + 0.2 != 0.3`) in ledger balances, EMI schedules, and tax lot calculations.
- **Decision**: All persisted monetary fields use `DecimalField`, and all domain services (`core/tax_engine.py`, `loans/refinance.py`, `investments/tax_lots.py`, `budgets/zero_based.py`, etc.) perform intermediate and final calculations using Python's `decimal.Decimal` with explicit quantization (`ROUND_HALF_UP`).
- **Consequences**: Exact cent-level reconciliation across transfers, split transactions, and amortization tables.

---

## ADR-004: Offline Scikit-learn & NumPy Forecasting with Explicit Disclaimers
- **Status**: Accepted
- **Context**: Users benefit from forward-looking expense, savings, and retirement projections, but statistical models must never be misrepresented as guaranteed financial advice or live market predictions.
- **Decision**: Implement offline forecasting (`forecasting/services.py`, `forecasting/monte_carlo.py`, `forecasting/runway.py`) using historical user records, moving averages, Linear Regression, Ridge regression, and stochastic Monte Carlo paths. Every API and UI response attaches an explicit `ESTIMATE ONLY` label and disclaimer.
- **Consequences**: Transparent, auditable projections that work offline without external data feeds.

---

## ADR-005: Per-User Cache Versioning & Invalidation
- **Status**: Accepted
- **Context**: Dashboard aggregations, analytics, and reports can be expensive to recompute on every page load, yet stale financial totals after a transaction edit erode user trust.
- **Decision**: Implement `core/cache_utils.py` with per-user cache version keys (`get_user_cache_version`, `invalidate_user_caches`, `cached_user_computation`). Any write operation on a user's financial records bumps their cache version key, immediately invalidating stale cached results in O(1).
- **Consequences**: Fast repeated reads with immediate consistency on mutations, without wildcard cache scans.
