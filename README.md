# WealthTrack — Enterprise Personal Finance Management Platform

WealthTrack is a **100% local-first**, enterprise-grade personal finance management platform built with **Python 3.12, Django, Django REST Framework, Bootstrap 5, Chart.js, Pandas, NumPy, and Scikit-learn**.

> **Zero API Key Policy**: No OpenAI, Gemini, Google, banking, or paid third-party API keys are required. All calculations, analytics, and Scikit-learn forecasts run locally.

## Implemented Core Modules
1. **Authentication & User Management**: Registration, Login, Logout, Local Password Reset workflow, Profile & Preferences, RBAC (`standard`, `advisor`, `admin`), brute-force lockout.
2. **Financial Dashboard**: Net worth, cash flow KPIs, 6-month Income vs Expenses chart, Expense Breakdown chart, Budget Utilization, Savings Progress, Date Range Filters.
3. **Multi-Account Management**: Checking, Savings, Credit Card, Cash, Digital Wallet, daily balance snapshots, atomic inter-account transfers.
4. **Income & Expense Management**: Full CRUD, custom categories, merchant & payment method tracking, global search, financial calendar.
5. **Budget Management**: Monthly/weekly/yearly/custom budgets, threshold & overspending alerts, comparison reports.
6. **Savings Management**: Savings goals, contributions, 6-month Emergency Fund planner.
7. **Investment Portfolio Tracking**: Stocks, mutual funds, fixed deposits, gold, weighted cost basis, manual valuations, P&L, asset allocation.
8. **Debt & Loan Management**: Personal, home, education, auto, credit card debt, EMI calculator, full amortization schedules.
9. **Recurring Transactions**: Weekly/biweekly/monthly/quarterly/yearly schedules, subscription tracking, due execution.
10. **Financial Analytics**: Pandas/NumPy annual reports, spending patterns, 100-point Personal Financial Health Score.
11. **Offline Financial Forecasting**: Moving averages, `LinearRegression`, and `Ridge` seasonal projections (clearly labeled as estimates).
12. **Import & Export**: CSV import with validation, CSV/Excel/PDF exports, JSON backup & restore.
13. **Notification Center**: Internal alert engine for budgets, recurring payments, loan EMIs, and savings goals.
14. **Enterprise Admin Console**: System health, DB statistics, user role management, system categories, audit logs.

## Quick Start
```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

## Documentation
- [Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE.md)
- [Installation](docs/INSTALLATION.md)
- [User Guide](docs/USER_GUIDE.md)
- [Developer Guide](docs/DEVELOPER_GUIDE.md)
- [Testing Guide](docs/TESTING.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Internal REST API](docs/API.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)
