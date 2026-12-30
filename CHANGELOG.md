# Changelog

## [1.1.0] - 2026-12-30
### Added
- **Calculators & Core Engines**: Offline Tax Estimator (`US`/`IN`/`UK`), Offline Currency Converter, Retirement/FIRE Planner, Financial Ratios Engine, Net Worth Projection Engine, and Interactive Calculators Hub (`/calculators/`).
- **Security & Performance**: `SecurityHeadersMiddleware`, `PasswordStrengthAnalyzer`, PII masking & IP anonymization, per-user O(1) cache versioning/invalidation, and `DatabaseError`-scoped audit/context logging.
- **Extended Domain Engines & REST APIs**:
  - Accounts: Statement Reconciliation, Credit Utilization, and Account Grouping.
  - Transactions: Rule-based Auto-Categorizer, Duplicate Detector, Split Transactions, and Bulk Operations.
  - Budgets & Savings: 50/30/20 Analyzer, Budget Rollover, Zero-Based Allocator, Surplus Allocator, and Round-Up Simulator.
  - Investments & Loans: CAGR/XIRR/Rebalancing, Dividend Tracker, FIFO Tax Lots, Refinance Break-Even, and Credit Card Payoff Trap Simulator.
  - Analytics, Forecasting & Ops: Z-score/IQR Anomaly Detection, Merchant Cohort Analytics, Seasonality Index, Monte Carlo Wealth Simulation, Cash Runway Estimator, Custom Report Builder, Tax Summary Export, Cash Flow Waterfall, Notification Digest, Session Security Audit, and Admin Diagnostics.
- **Interactive UI Integrations**: Live UI widgets on Accounts, Budgets, Loans, Forecasting, and Reports pages backed by `/api/v1/` endpoints.
- **Documentation**: Added `docs/ADR.md`, `docs/FORMULAS.md`, `docs/SECURITY.md`, `docs/RUNBOOK.md`, and expanded `docs/API.md`.

## [1.0.0] - 2026-12-29
### Added
- Complete 18-app modular Django + DRF + Bootstrap 5 + Chart.js platform.
- Custom UUID `User` model with RBAC (`standard`, `advisor`, `admin`), brute-force lockout, and local password reset workflow.
- Multi-account management, balance snapshots, and atomic inter-account transfers.
- Unified `Transaction` ledger, Income & Expense management, custom categories, global search, and financial calendar.
- Budgets with utilization tracking and threshold/overspending alerts.
- Savings Goals, contributions, and 6-month Emergency Fund planner.
- Manual-valuation Investment Portfolio tracking with weighted cost basis and P&L.
- Debt & Loan management with EMI calculator and full amortization schedules.
- Recurring transactions and subscription cost tracking.
- Pandas/NumPy financial analytics and 100-point Personal Financial Health Score.
- Offline Scikit-learn forecasting (`LinearRegression`, `Ridge` seasonal, moving averages) clearly labeled as estimates.
- CSV import with row-level error reporting, CSV/Excel/PDF exports, and JSON backup/restore.
- Internal Notification Center, Audit Trail, and Enterprise Admin Console.
- Light and Dark themes, Dockerfile, Docker Compose, GitHub Actions CI, and 504 automated tests.
