"""Account grouping and multi-currency portfolio normalization."""

from collections import defaultdict
from decimal import Decimal
from typing import Any

from accounts.models import Account
from core.currency_converter import OfflineCurrencyConverter
from core.utils import quantize_money


class AccountGroupingService:
    """Groups accounts into Liquid Cash, Revolving Credit, Brokerage, and Other."""

    GROUP_MAP = {
        Account.AccountType.CHECKING: "Liquid Cash",
        Account.AccountType.SAVINGS: "Liquid Cash",
        Account.AccountType.CASH: "Liquid Cash",
        Account.AccountType.DIGITAL_WALLET: "Liquid Cash",
        Account.AccountType.CREDIT_CARD: "Credit & Liabilities",
        Account.AccountType.INVESTMENT: "Brokerage & Investments",
        Account.AccountType.OTHER: "Other Accounts",
    }

    @classmethod
    def get_grouped_accounts(cls, user, target_currency: str = "USD") -> dict[str, Any]:
        """Group active accounts with normalized subtotals in target_currency."""
        converter = OfflineCurrencyConverter()
        accounts = list(Account.objects.filter(user=user, is_active=True))
        groups: dict[str, dict[str, Any]] = defaultdict(lambda: {"subtotal": Decimal("0.00"), "accounts": []})

        for acc in accounts:
            grp = cls.GROUP_MAP.get(acc.account_type, "Other Accounts")
            norm_bal = converter.convert(acc.balance, acc.currency, target_currency)
            groups[grp]["subtotal"] = quantize_money(groups[grp]["subtotal"] + norm_bal)
            groups[grp]["accounts"].append(
                {
                    "id": str(acc.id),
                    "name": acc.name,
                    "currency": acc.currency,
                    "native_balance": acc.balance,
                    "normalized_balance": norm_bal,
                }
            )

        return {"target_currency": target_currency, "groups": dict(groups)}
