# WealthTrack Database Architecture

## Relational Schema Summary
All primary domain tables use UUIDv4 primary keys (`UUIDTimeStampedModel` / `SoftDeleteModel`) and explicit `db_table` names prefixed with `wt_`.

| Table | Model | App | Key Relationships & Constraints |
|---|---|---|---|
| `wt_users` | `User` | `authentication` | Unique `email`, `username`; indexed `(email, is_active)`, `(role, is_active)` |
| `wt_user_profiles` | `UserProfile` | `authentication` | 1:1 `User` |
| `wt_user_preferences` | `UserPreference` | `authentication` | 1:1 `User` |
| `wt_password_reset_tokens` | `LocalPasswordResetToken` | `authentication` | FK `User`, unique `token` |
| `wt_accounts` | `Account` | `accounts` | FK `User`, unique active `(user, name)` |
| `wt_account_balance_snapshots` | `AccountBalanceSnapshot` | `accounts` | FK `Account`, unique `(account, snapshot_date)` |
| `wt_account_transfers` | `AccountTransfer` | `accounts` | FK `User`, `from_account`, `to_account` |
| `wt_income_categories` | `IncomeCategory` | `transactions` | FK `User` (nullable for system defaults) |
| `wt_expense_categories` | `ExpenseCategory` | `transactions` | FK `User` (nullable for system defaults) |
| `wt_transaction_tags` | `TransactionTag` | `transactions` | FK `User`, unique `(user, name)` |
| `wt_transactions` | `Transaction` | `transactions` | FK `User`, `Account`, `IncomeCategory`, `ExpenseCategory`; M2M `tags` |
| `wt_budgets` | `Budget` | `budgets` | FK `User`, `ExpenseCategory` |
| `wt_budget_alerts` | `BudgetAlert` | `budgets` | FK `User`, `Budget` |
| `wt_savings_goals` | `SavingsGoal` | `savings` | FK `User`, `Account` (optional) |
| `wt_savings_contributions` | `SavingsContribution` | `savings` | FK `User`, `SavingsGoal` |
| `wt_investments` | `Investment` | `investments` | FK `User` |
| `wt_investment_transactions` | `InvestmentTransaction` | `investments` | FK `User`, `Investment` |
| `wt_portfolio_snapshots` | `PortfolioValuationSnapshot` | `investments` | FK `User` |
| `wt_loans` | `Loan` | `loans` | FK `User` |
| `wt_loan_payments` | `LoanPayment` | `loans` | FK `User`, `Loan` |
| `wt_recurring_transactions` | `RecurringTransaction` | `recurring` | FK `User`, `Account` |
| `wt_recurring_execution_logs` | `RecurringExecutionLog` | `recurring` | FK `RecurringTransaction`, `Transaction` |
| `wt_notifications` | `Notification` | `notifications` | FK `User`; indexed `(user, is_read, created_at)` |
| `wt_financial_reports` | `FinancialReport` | `reports` | FK `User` |
| `wt_import_jobs` | `ImportJob` | `reports` | FK `User` |
| `wt_audit_logs` | `AuditLog` | `audit` | FK `User` (SET_NULL); indexed `(entity_type, entity_id)` |
| `wt_user_activity_logs` | `UserActivityLog` | `audit` | FK `User`; indexed `(user, created_at)` |
