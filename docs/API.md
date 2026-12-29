# WealthTrack Internal REST API

Interactive OpenAPI/Swagger documentation is served locally at `/api/docs/` (schema at `/api/schema/`).

## Authentication
- Session Authentication (browser)
- JWT Bearer Authentication (`/api/v1/auth/token/` and `/api/v1/auth/token/refresh/`)

## Core Endpoints (`/api/v1/`)
- `auth/`: `register/`, `token/`, `token/refresh/`, `me/`, `change-password/`, `password-reset/`
- `accounts/`: CRUD, `summary/`, `transfer/`
- `transactions/`: CRUD, `income-categories/`, `expense-categories/`, `tags/`
- `income/summary/` & `expenses/summary/`
- `budgets/`: CRUD, `comparison/`, `alerts/`
- `savings/`: CRUD, `{id}/contribute/`, `emergency_fund/`
- `investments/`: CRUD, `summary/`, `{id}/record_transaction/`
- `loans/`: CRUD, `{id}/schedule/`, `{id}/pay/`
- `recurring/`: CRUD, `process_due/`
- `dashboard/summary/`
- `analytics/overview/`
- `forecasting/predict/`
- `reports/import-csv/`
- `notifications/`: CRUD, `{id}/mark_read/`, `mark_all_read/`
- `audit/logs/` & `audit/activity/`
- `admin/stats/` (Admin role only)
