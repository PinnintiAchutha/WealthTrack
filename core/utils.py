"""Shared financial formatting and date calculation utilities."""

from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

CURRENCY_SYMBOLS: dict[str, str] = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "INR": "₹",
    "JPY": "¥",
    "CAD": "C$",
    "AUD": "A$",
    "CHF": "CHF ",
    "SGD": "S$",
    "AED": "AED ",
}


def quantize_money(amount: Decimal | float | int | str) -> Decimal:
    """Round a numeric value to 2 decimal places using standard financial rounding."""
    return Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def format_currency(amount: Decimal | float | int, currency: str = "USD") -> str:
    """Format a monetary amount with its currency symbol."""
    dec = quantize_money(amount)
    symbol = CURRENCY_SYMBOLS.get(currency.upper(), f"{currency.upper()} ")
    if dec < 0:
        return f"-{symbol}{abs(dec):,.2f}"
    return f"{symbol}{dec:,.2f}"


def get_month_bounds(target_date: date | None = None) -> tuple[date, date]:
    """Return the first and last date of the month for target_date."""
    ref = target_date or date.today()
    first_day = ref.replace(day=1)
    last_day = ref.replace(day=monthrange(ref.year, ref.month)[1])
    return first_day, last_day


def get_week_bounds(target_date: date | None = None) -> tuple[date, date]:
    """Return Monday and Sunday of the week containing target_date."""
    ref = target_date or date.today()
    start = ref - timedelta(days=ref.weekday())
    end = start + timedelta(days=6)
    return start, end


def get_year_bounds(year: int | None = None) -> tuple[date, date]:
    """Return Jan 1 and Dec 31 for the given year."""
    y = year or date.today().year
    return date(y, 1, 1), date(y, 12, 31)


def calculate_percentage_change(current: Decimal, previous: Decimal) -> Decimal:
    """Compute percentage change between two values safely."""
    if previous == Decimal("0.00"):
        return Decimal("100.00") if current > Decimal("0.00") else Decimal("0.00")
    change = ((current - previous) / abs(previous)) * Decimal("100.00")
    return quantize_money(change)
