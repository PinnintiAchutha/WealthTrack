"""Services for CSV import/export, Excel workbooks, PDF reports, and JSON backup/restore."""

import csv
from datetime import date
from decimal import Decimal, InvalidOperation
import io
import json
from typing import Any

from django.db import transaction
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from accounts.models import Account
from accounts.services import AccountService
from budgets.models import Budget
from core.validators import sanitize_csv_cell
from investments.models import Investment
from loans.models import Loan
from savings.models import SavingsGoal
from transactions.models import ExpenseCategory, IncomeCategory, Transaction
from transactions.services import TransactionService

from .models import FinancialReport, ImportJob


class ImportExportService:
    """Handles all local file import, export, PDF reporting, and backup operations."""

    @staticmethod
    def import_transactions_csv(user, file_content: str, file_name: str, default_account: Account) -> ImportJob:
        """Import transactions from CSV text with row-level validation and error reporting."""
        reader = csv.DictReader(io.StringIO(file_content))
        total = 0
        imported = 0
        errors: list[dict[str, Any]] = []

        inc_cats = {
            c.name.lower(): c for c in TransactionService.get_available_income_categories(user)
        }
        exp_cats = {
            c.name.lower(): c for c in TransactionService.get_available_expense_categories(user)
        }

        for row_num, row in enumerate(reader, start=2):
            total += 1
            try:
                txn_type = (row.get("type") or row.get("transaction_type") or "").strip().lower()
                if txn_type not in {Transaction.TransactionType.INCOME, Transaction.TransactionType.EXPENSE}:
                    raise ValueError(f"Invalid transaction type '{txn_type}'. Must be 'income' or 'expense'.")

                raw_amt = (row.get("amount") or "").strip()
                amount = Decimal(raw_amt)
                if amount <= Decimal("0.00"):
                    raise ValueError("Amount must be greater than zero.")

                raw_date = (row.get("date") or row.get("transaction_date") or "").strip()
                txn_date = date.fromisoformat(raw_date)

                title = (row.get("title") or "").strip()
                if not title:
                    raise ValueError("Title is required.")

                cat_name = (row.get("category") or "").strip().lower()
                inc_cat = inc_cats.get(cat_name) if txn_type == "income" else None
                exp_cat = exp_cats.get(cat_name) if txn_type == "expense" else None

                TransactionService.record_transaction(
                    user=user,
                    account=default_account,
                    transaction_type=txn_type,
                    amount=amount,
                    title=title,
                    transaction_date=txn_date,
                    income_category=inc_cat,
                    expense_category=exp_cat,
                    merchant=(row.get("merchant") or "").strip(),
                    source_name=(row.get("source") or row.get("source_name") or "").strip(),
                    payment_method=(row.get("payment_method") or Transaction.PaymentMethod.BANK_TRANSFER).strip(),
                    notes=(row.get("notes") or "").strip(),
                )
                imported += 1
            except (ValueError, InvalidOperation, Exception) as exc:
                errors.append({"row": row_num, "error": str(exc)})

        status_val = ImportJob.Status.COMPLETED
        if errors and imported > 0:
            status_val = ImportJob.Status.PARTIAL
        elif errors and imported == 0:
            status_val = ImportJob.Status.FAILED

        return ImportJob.objects.create(
            user=user,
            file_name=file_name[:255],
            total_rows=total,
            imported_rows=imported,
            failed_rows=len(errors),
            errors=errors[:100],
            status=status_val,
        )

    @staticmethod
    def export_transactions_csv(
        user,
        start_date: date | None = None,
        end_date: date | None = None,
        transaction_type: str | None = None,
    ) -> str:
        """Export filtered transactions to a formula-safe CSV string."""
        qs = TransactionService.filter_transactions(
            user,
            transaction_type=transaction_type,
            start_date=start_date,
            end_date=end_date,
        )
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Date",
                "Type",
                "Title",
                "Category",
                "Account",
                "Amount",
                "Payment Method",
                "Merchant / Source",
                "Notes",
            ]
        )
        count = 0
        for t in qs:
            count += 1
            writer.writerow(
                [
                    t.transaction_date.isoformat(),
                    t.transaction_type,
                    sanitize_csv_cell(t.title),
                    sanitize_csv_cell(t.category_name),
                    sanitize_csv_cell(t.account.name),
                    str(t.amount),
                    t.payment_method,
                    sanitize_csv_cell(t.merchant or t.source_name),
                    sanitize_csv_cell(t.notes),
                ]
            )

        FinancialReport.objects.create(
            user=user,
            title="Transactions CSV Export",
            report_type=FinancialReport.ReportType.CUSTOM,
            export_format=FinancialReport.ExportFormat.CSV,
            period_start=start_date,
            period_end=end_date,
            row_count=count,
        )
        return output.getvalue()

    @staticmethod
    def export_excel_workbook(user, start_date: date | None = None, end_date: date | None = None) -> bytes:
        """Build a styled multi-sheet Excel (.xlsx) financial workbook."""
        wb = Workbook()
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")

        def _style_headers(ws, headers: list[str]) -> None:
            ws.append(headers)
            for cell in ws[1]:
                cell.font = header_font
                cell.fill = header_fill

        # Sheet 1: Transactions
        ws_txn = wb.active
        ws_txn.title = "Transactions"
        _style_headers(ws_txn, ["Date", "Type", "Title", "Category", "Account", "Amount", "Method"])
        txns = TransactionService.filter_transactions(user, start_date=start_date, end_date=end_date)
        for t in txns:
            ws_txn.append(
                [
                    t.transaction_date.isoformat(),
                    t.transaction_type,
                    t.title,
                    t.category_name,
                    t.account.name,
                    float(t.amount),
                    t.payment_method,
                ]
            )

        # Sheet 2: Accounts
        ws_acc = wb.create_sheet("Accounts")
        _style_headers(ws_acc, ["Account", "Type", "Institution", "Currency", "Balance"])
        for a in Account.objects.filter(user=user):
            ws_acc.append([a.name, a.get_account_type_display(), a.institution, a.currency, float(a.balance)])

        # Sheet 3: Investments
        ws_inv = wb.create_sheet("Investments")
        _style_headers(ws_inv, ["Name", "Asset Class", "Quantity", "Cost Basis", "Current Value", "P&L"])
        for inv in Investment.objects.filter(user=user):
            ws_inv.append(
                [
                    inv.name,
                    inv.get_asset_class_display(),
                    float(inv.quantity),
                    float(inv.cost_basis),
                    float(inv.current_value),
                    float(inv.unrealized_pnl),
                ]
            )

        # Sheet 4: Loans
        ws_loan = wb.create_sheet("Loans")
        _style_headers(ws_loan, ["Loan", "Type", "Principal", "Outstanding", "Rate %", "EMI", "Status"])
        for ln in Loan.objects.filter(user=user):
            ws_loan.append(
                [
                    ln.name,
                    ln.get_loan_type_display(),
                    float(ln.principal_amount),
                    float(ln.outstanding_balance),
                    float(ln.annual_interest_rate),
                    float(ln.emi_amount),
                    ln.status,
                ]
            )

        buf = io.BytesIO()
        wb.save(buf)

        FinancialReport.objects.create(
            user=user,
            title="WealthTrack Financial Workbook",
            report_type=FinancialReport.ReportType.CUSTOM,
            export_format=FinancialReport.ExportFormat.XLSX,
            period_start=start_date,
            period_end=end_date,
            row_count=txns.count(),
        )
        return buf.getvalue()

    @staticmethod
    def generate_pdf_report(user, start_date: date | None = None, end_date: date | None = None) -> bytes:
        """Generate an executive PDF financial report using ReportLab."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph("WealthTrack Financial Report", styles["Title"]))
        period_str = (
            f"Period: {start_date.isoformat() if start_date else 'All Time'} to "
            f"{end_date.isoformat() if end_date else timezone.localdate().isoformat()}"
        )
        elements.append(Paragraph(f"User: {user.email} | {period_str}", styles["Normal"]))
        elements.append(Spacer(1, 14))

        acc_summary = AccountService.get_account_summary(user)
        txns = TransactionService.filter_transactions(user, start_date=start_date, end_date=end_date)
        inc_total = sum((t.amount for t in txns if t.transaction_type == "income"), Decimal("0.00"))
        exp_total = sum((t.amount for t in txns if t.transaction_type == "expense"), Decimal("0.00"))

        summary_table = Table(
            [
                ["Metric", "Value"],
                ["Net Worth", f"{acc_summary['net_worth']}"],
                ["Total Assets", f"{acc_summary['total_assets']}"],
                ["Total Liabilities", f"{acc_summary['total_liabilities']}"],
                ["Period Income", f"{inc_total}"],
                ["Period Expenses", f"{exp_total}"],
                ["Period Net Savings", f"{inc_total - exp_total}"],
            ],
            colWidths=[220, 220],
        )
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(Paragraph("Executive Summary", styles["Heading2"]))
        elements.append(summary_table)
        elements.append(Spacer(1, 16))

        elements.append(Paragraph("Recent Transactions (Top 30)", styles["Heading2"]))
        txn_rows = [["Date", "Type", "Title", "Category", "Amount"]]
        for t in txns[:30]:
            txn_rows.append(
                [t.transaction_date.isoformat(), t.transaction_type.upper(), t.title[:35], t.category_name[:22], str(t.amount)]
            )
        if len(txn_rows) == 1:
            txn_rows.append(["-", "-", "No transactions in selected period", "-", "0.00"])

        txn_table = Table(txn_rows, colWidths=[75, 55, 165, 95, 70])
        txn_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(txn_table)

        doc.build(elements)
        FinancialReport.objects.create(
            user=user,
            title="WealthTrack PDF Financial Report",
            report_type=FinancialReport.ReportType.CUSTOM,
            export_format=FinancialReport.ExportFormat.PDF,
            period_start=start_date,
            period_end=end_date,
            row_count=txns.count(),
        )
        return buf.getvalue()

    @staticmethod
    def export_backup_json(user) -> str:
        """Create a complete JSON backup of the user's financial data."""
        payload = {
            "exported_at": timezone.now().isoformat(),
            "user_email": user.email,
            "accounts": [
                {
                    "name": a.name,
                    "institution": a.institution,
                    "account_type": a.account_type,
                    "currency": a.currency,
                    "balance": str(a.balance),
                }
                for a in Account.objects.filter(user=user)
            ],
            "budgets": [
                {
                    "name": b.name,
                    "period_type": b.period_type,
                    "limit_amount": str(b.limit_amount),
                }
                for b in Budget.objects.filter(user=user)
            ],
            "savings_goals": [
                {
                    "name": g.name,
                    "goal_type": g.goal_type,
                    "target_amount": str(g.target_amount),
                    "current_amount": str(g.current_amount),
                }
                for g in SavingsGoal.objects.filter(user=user)
            ],
            "transactions": [
                {
                    "title": t.title,
                    "transaction_type": t.transaction_type,
                    "amount": str(t.amount),
                    "transaction_date": t.transaction_date.isoformat(),
                    "account_name": t.account.name,
                    "merchant": t.merchant,
                    "source_name": t.source_name,
                    "notes": t.notes,
                }
                for t in Transaction.objects.filter(user=user).select_related("account")
            ],
        }
        return json.dumps(payload, indent=2)

    @staticmethod
    @transaction.atomic
    def restore_backup_json(user, json_text: str) -> dict[str, int]:
        """Restore accounts and transactions from a JSON backup."""
        data = json.loads(json_text)
        restored_accounts = 0
        restored_txns = 0

        account_map: dict[str, Account] = {a.name: a for a in Account.objects.filter(user=user)}
        for acc_data in data.get("accounts", []):
            name = acc_data["name"]
            if name not in account_map:
                account_map[name] = AccountService.create_account(
                    user=user,
                    name=name,
                    institution=acc_data.get("institution", ""),
                    account_type=acc_data.get("account_type", Account.AccountType.CHECKING),
                    currency=acc_data.get("currency", "USD"),
                    balance=Decimal(acc_data.get("balance", "0.00")),
                )
                restored_accounts += 1

        for t_data in data.get("transactions", []):
            acc = account_map.get(t_data.get("account_name"))
            if not acc:
                continue
            Transaction.objects.create(
                user=user,
                account=acc,
                title=t_data["title"],
                transaction_type=t_data["transaction_type"],
                amount=Decimal(t_data["amount"]),
                transaction_date=date.fromisoformat(t_data["transaction_date"]),
                merchant=t_data.get("merchant", ""),
                source_name=t_data.get("source_name", ""),
                notes=t_data.get("notes", ""),
            )
            restored_txns += 1

        return {"accounts_restored": restored_accounts, "transactions_restored": restored_txns}
