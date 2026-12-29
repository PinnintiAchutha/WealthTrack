"""Bank statement reconciliation engine for WealthTrack accounts."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from accounts.models import Account
from core.utils import quantize_money
from transactions.models import Transaction


@dataclass(frozen=True)
class StatementLine:
    """Represents a single line item from a manual or CSV bank statement."""

    entry_date: date
    amount: Decimal
    transaction_type: str  # 'income' or 'expense'
    description: str = ""


class AccountReconciliationService:
    """Matches statement lines against ledger transactions and identifies discrepancies."""

    @staticmethod
    def reconcile_account(
        account: Account,
        statement_lines: list[StatementLine],
        statement_ending_balance: Decimal,
        date_tolerance_days: int = 2,
    ) -> dict[str, Any]:
        """Reconcile an account against a list of statement entries."""
        if not statement_lines:
            diff = quantize_money(statement_ending_balance - account.balance)
            return {
                "account_id": str(account.id),
                "ledger_balance": account.balance,
                "statement_ending_balance": quantize_money(statement_ending_balance),
                "balance_discrepancy": diff,
                "is_reconciled": diff == Decimal("0.00"),
                "matched_count": 0,
                "unmatched_statement_lines": [],
                "unmatched_ledger_transactions": [],
            }

        min_date = min(line.entry_date for line in statement_lines) - timedelta(days=date_tolerance_days)
        max_date = max(line.entry_date for line in statement_lines) + timedelta(days=date_tolerance_days)

        ledger_txns = list(
            Transaction.objects.filter(
                account=account,
                transaction_date__gte=min_date,
                transaction_date__lte=max_date,
            ).order_by("transaction_date")
        )
        matched_txn_ids: set[str] = set()
        matched_pairs: list[dict[str, Any]] = []
        unmatched_statement: list[dict[str, Any]] = []

        for line in statement_lines:
            target_amt = quantize_money(abs(line.amount))
            match = None
            for txn in ledger_txns:
                if str(txn.id) in matched_txn_ids:
                    continue
                if txn.transaction_type != line.transaction_type:
                    continue
                if txn.amount != target_amt:
                    continue
                if abs((txn.transaction_date - line.entry_date).days) <= date_tolerance_days:
                    match = txn
                    break

            if match:
                matched_txn_ids.add(str(match.id))
                matched_pairs.append(
                    {
                        "statement_date": line.entry_date.isoformat(),
                        "ledger_date": match.transaction_date.isoformat(),
                        "amount": str(target_amt),
                        "title": match.title,
                    }
                )
            else:
                unmatched_statement.append(
                    {
                        "date": line.entry_date.isoformat(),
                        "type": line.transaction_type,
                        "amount": str(target_amt),
                        "description": line.description,
                    }
                )

        unmatched_ledger = [
            {
                "id": str(t.id),
                "date": t.transaction_date.isoformat(),
                "type": t.transaction_type,
                "amount": str(t.amount),
                "title": t.title,
            }
            for t in ledger_txns
            if str(t.id) not in matched_txn_ids
        ]

        diff = quantize_money(statement_ending_balance - account.balance)
        return {
            "account_id": str(account.id),
            "ledger_balance": account.balance,
            "statement_ending_balance": quantize_money(statement_ending_balance),
            "balance_discrepancy": diff,
            "is_reconciled": diff == Decimal("0.00") and not unmatched_statement and not unmatched_ledger,
            "matched_count": len(matched_pairs),
            "matched_pairs": matched_pairs,
            "unmatched_statement_lines": unmatched_statement,
            "unmatched_ledger_transactions": unmatched_ledger,
        }
