# WealthTrack System Architecture

## Overview
WealthTrack follows a modular, layered Django architecture with strict separation of concerns:

1. **Presentation Layer**: Django Templates (Bootstrap 5 + Chart.js) and Django REST Framework ViewSets/APIViews.
2. **Service Layer (`services.py`)**: All business logic, atomic transactions, financial calculations, Pandas/NumPy analytics, and Scikit-learn forecasting reside in dedicated service classes.
3. **Domain / Data Layer (`models.py`)**: Normalized relational models with UUID primary keys, soft-deletion (`core.models.SoftDeleteModel`), database indexes, and unique constraints.
4. **Cross-Cutting Concerns**: `core/` (validators, pagination, RBAC permissions, exception handling, financial calculators) and `audit/` (immutable `AuditLog` + `AuditActivityMiddleware`).

## Applications (18 Modules)
- `core`: Base models, validators, exceptions, permissions, currency/date utils, offline calculators.
- `authentication`: Custom `User` (RBAC: `standard`, `advisor`, `admin`), `UserProfile`, `UserPreference`, `LocalPasswordResetToken`.
- `accounts`: Multi-account management, daily balance snapshots, atomic inter-account transfers.
- `transactions`: Unified ledger (`Transaction`), `IncomeCategory`, `ExpenseCategory`, `TransactionTag`, global search, financial calendar.
- `income` & `expenses`: Specialized cash-flow summaries, merchant & payment method analytics.
- `budgets`: Period budgets (monthly/weekly/yearly/custom), utilization, `BudgetAlert` engine.
- `savings`: `SavingsGoal`, `SavingsContribution`, 6-month emergency fund planner.
- `investments`: Manual-valuation portfolio tracking, weighted average cost basis, unrealized P&L, asset allocation.
- `loans`: Debt tracking, EMI calculator, amortization schedules, principal/interest payment splitting.
- `recurring`: Scheduled recurring transactions, subscriptions, automated due execution.
- `dashboard`: Main KPI & 6-month trend aggregation.
- `analytics`: Pandas/NumPy annual reports, spending patterns, and 100-point Personal Financial Health Score.
- `forecasting`: Offline moving averages, `LinearRegression`, and `Ridge` seasonal projections (labeled as estimates).
- `reports`: CSV import/export, styled Excel (`.xlsx`), ReportLab PDF reports, JSON backup/restore.
- `notifications`: Internal in-app notification center.
- `audit`: Immutable audit trail and HTTP write activity logging.
- `administration`: Enterprise admin console, system health, DB stats, user role management.
