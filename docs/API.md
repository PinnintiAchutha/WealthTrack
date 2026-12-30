# WealthTrack Internal REST API

Interactive OpenAPI/Swagger documentation is served locally at `/api/docs/` (schema at `/api/schema/`).

## Authentication
- Session Authentication (browser)
- JWT Bearer Authentication (`/api/v1/auth/token/` and `/api/v1/auth/token/refresh/`)

## Core & Extended Endpoints (`/api/v1/`)

### Authentication (`auth/`)
- `POST /api/v1/auth/register/` — Register a new user
- `POST /api/v1/auth/token/` — Obtain JWT access & refresh tokens
- `POST /api/v1/auth/token/refresh/` — Refresh JWT access token
- `GET /api/v1/auth/me/` — Current user profile & role
- `POST /api/v1/auth/change-password/` — Update password
- `POST /api/v1/auth/password-reset/` — Local development password reset

### Calculators (`calculators/`)
- `POST /api/v1/calculators/tax-estimate/` — Offline US/IN/UK tax & capital gains estimator
- `POST /api/v1/calculators/currency-convert/` — Offline currency converter
- `POST /api/v1/calculators/retirement/` — FIRE target & drawdown simulator
- `GET /api/v1/calculators/financial-ratios/` — Personal financial ratios
- `POST /api/v1/calculators/net-worth-projection/` — Multi-year net worth projection

### Accounts (`accounts/`)
- `GET, POST /api/v1/accounts/accounts/` — Account CRUD
- `GET /api/v1/accounts/accounts/summary/` — Assets, liabilities, net worth
- `POST /api/v1/accounts/accounts/transfer/` — Atomic inter-account transfer
- `GET /api/v1/accounts/accounts/credit_utilization/` — Per-card & overall utilization
- `GET /api/v1/accounts/accounts/grouped/` — Grouped balance summary
- `POST /api/v1/accounts/accounts/{id}/reconcile/` — Statement reconciliation

### Transactions (`transactions/`)
- `GET, POST /api/v1/transactions/transactions/` — Transaction CRUD
- `POST /api/v1/transactions/transactions/auto_categorize/` — Rule-based auto-categorizer
- `GET /api/v1/transactions/transactions/duplicates/` — Duplicate transaction detector
- `POST /api/v1/transactions/transactions/bulk_delete/` — Bulk transaction removal
- `GET /api/v1/transactions/income-categories/`, `expense-categories/`, `tags/`

### Income & Expenses (`income/`, `expenses/`)
- `GET /api/v1/income/summary/` — Monthly & yearly income summary
- `GET /api/v1/expenses/summary/` — Monthly & category expense summary

### Budgets (`budgets/`)
- `GET, POST /api/v1/budgets/budgets/` — Budget CRUD
- `GET /api/v1/budgets/budgets/comparison/` — Budget vs actual comparison
- `GET /api/v1/budgets/budgets/alerts/` — Active budget alerts
- `GET /api/v1/budgets/budgets/rule_50_30_20/` — 50/30/20 Needs/Wants/Savings analyzer
- `POST /api/v1/budgets/budgets/rollover/` — Carryover/rollover engine
- `POST /api/v1/budgets/budgets/zero_based/` — Zero-based budget allocator

### Savings (`savings/`)
- `GET, POST /api/v1/savings/goals/` — Savings Goal CRUD
- `POST /api/v1/savings/goals/{id}/contribute/` — Record goal contribution
- `GET /api/v1/savings/goals/emergency_fund/` — 6-month emergency fund status
- `POST /api/v1/savings/goals/allocate_surplus/` — Priority-weighted surplus allocator
- `POST /api/v1/savings/goals/roundup_simulation/` — Spare-change round-up simulator

### Investments (`investments/`)
- `GET, POST /api/v1/investments/investments/` — Portfolio holding CRUD
- `GET /api/v1/investments/investments/summary/` — Portfolio valuation & allocation
- `POST /api/v1/investments/investments/{id}/record_transaction/` — Buy/sell/dividend entry
- `GET /api/v1/investments/investments/dividends/` — Dividend yield & income tracker
- `GET /api/v1/investments/investments/realized_gains/` — FIFO tax-lot realized gains
- `POST /api/v1/investments/investments/rebalance/` — Target allocation rebalance plan

### Loans & Debt (`loans/`)
- `GET, POST /api/v1/loans/loans/` — Loan CRUD
- `GET /api/v1/loans/loans/{id}/schedule/` — Amortization schedule
- `POST /api/v1/loans/loans/{id}/pay/` — Record loan payment
- `POST /api/v1/loans/loans/{id}/prepayment_simulation/` — Extra payment interest/time savings
- `POST /api/v1/loans/loans/{id}/refinance_comparison/` — Refinance break-even analysis
- `POST /api/v1/loans/loans/credit_card_payoff/` — Minimum trap vs fixed payoff simulator

### Analytics, Forecasting, Reports & Operations
- `GET /api/v1/dashboard/summary/`, `GET /api/v1/dashboard/waterfall/`
- `GET /api/v1/analytics/overview/`, `/anomalies/`, `/merchants/`, `/seasonality/`
- `GET /api/v1/forecasting/predict/`, `POST /api/v1/forecasting/monte-carlo/`, `GET /api/v1/forecasting/cash-runway/`
- `POST /api/v1/reports/import-csv/`, `POST /api/v1/reports/custom/`, `GET /api/v1/reports/tax-summary/`
- `GET /api/v1/notifications/digest/`, `{id}/mark_read/`, `mark_all_read/`
- `GET /api/v1/audit/logs/`, `GET /api/v1/audit/activity/`
- `GET /api/v1/admin/stats/`, `GET /api/v1/admin/diagnostics/` (Admin role only)
