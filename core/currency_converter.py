"""Offline multi-currency reference converter (zero external FX APIs)."""

from decimal import Decimal

from core.exceptions import WealthTrackError
from core.utils import quantize_money

# Static offline reference rates relative to 1 USD (for local planning only)
REFERENCE_RATES_TO_USD: dict[str, Decimal] = {
    "USD": Decimal("1.0000"),
    "EUR": Decimal("0.9200"),
    "GBP": Decimal("0.7900"),
    "INR": Decimal("84.5000"),
    "JPY": Decimal("154.0000"),
    "CAD": Decimal("1.3900"),
    "AUD": Decimal("1.5300"),
    "CHF": Decimal("0.8800"),
    "SGD": Decimal("1.3400"),
    "AED": Decimal("3.6725"),
}


class OfflineCurrencyConverter:
    """Converts monetary amounts locally using reference or user-supplied rates."""

    def __init__(self, custom_rates: dict[str, Decimal] | None = None) -> None:
        self.rates = dict(REFERENCE_RATES_TO_USD)
        if custom_rates:
            for code, rate in custom_rates.items():
                if Decimal(str(rate)) <= Decimal("0"):
                    raise WealthTrackError(f"Exchange rate for {code} must be positive.", code="invalid_rate")
                self.rates[code.upper()] = Decimal(str(rate))

    def convert(self, amount: Decimal, from_currency: str, to_currency: str) -> Decimal:
        """Convert an amount from source currency to target currency."""
        src = from_currency.upper().strip()
        dst = to_currency.upper().strip()
        if src not in self.rates:
            raise WealthTrackError(f"Unsupported source currency: {src}", code="unsupported_currency")
        if dst not in self.rates:
            raise WealthTrackError(f"Unsupported target currency: {dst}", code="unsupported_currency")
        if src == dst:
            return quantize_money(amount)

        usd_amount = Decimal(str(amount)) / self.rates[src]
        converted = usd_amount * self.rates[dst]
        return quantize_money(converted)

    def normalize_balances(self, balances: list[tuple[Decimal, str]], target_currency: str = "USD") -> Decimal:
        """Sum a list of (amount, currency) pairs normalized into target_currency."""
        total = Decimal("0.00")
        for amt, curr in balances:
            total += self.convert(amt, curr, target_currency)
        return quantize_money(total)
