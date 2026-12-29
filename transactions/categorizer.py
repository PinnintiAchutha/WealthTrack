"""Rule-based offline transaction auto-categorization engine."""

from typing import Any


DEFAULT_EXPENSE_RULES: dict[str, tuple[str, ...]] = {
    "Groceries": ("grocery", "supermarket", "freshmart", "wholefoods", "trader", "aldi", "kroger", "walmart"),
    "Dining Out": ("cafe", "coffee", "starbucks", "restaurant", "bistro", "pizza", "burger", "dining"),
    "Housing & Rent": ("rent", "mortgage", "apartment", "lease", "hoa", "property"),
    "Utilities & Internet": ("electric", "water", "gas", "internet", "fiber", "power", "telecom", "mobile"),
    "Transportation": ("uber", "lyft", "fuel", "petrol", "metro", "transit", "parking", "airline"),
    "Healthcare & Insurance": ("pharmacy", "hospital", "clinic", "dental", "medical", "insurance"),
    "Subscriptions": ("netflix", "spotify", "icloud", "subscription", "membership", "hosting"),
    "Entertainment & Media": ("cinema", "movie", "concert", "theater", "gaming", "steam"),
    "Education & Learning": ("tuition", "udemy", "coursera", "book", "university", "school"),
    "Travel & Vacation": ("hotel", "airbnb", "flight", "resort", "booking"),
}

DEFAULT_INCOME_RULES: dict[str, tuple[str, ...]] = {
    "Salary": ("salary", "payroll", "paycheck", "wages", "stipend"),
    "Freelance": ("freelance", "consulting", "advisory", "contract", "invoice"),
    "Business": ("revenue", "sales", "business", "payout"),
    "Rental Income": ("tenant", "rental", "lease income"),
    "Dividends & Interest": ("dividend", "interest", "yield", "coupon"),
}


class TransactionAutoCategorizer:
    """Suggests an income or expense category locally based on title/merchant keywords."""

    def __init__(self, custom_rules: dict[str, tuple[str, ...]] | None = None) -> None:
        self.custom_rules = custom_rules or {}

    def suggest_category(self, title: str, merchant: str = "", transaction_type: str = "expense") -> dict[str, Any]:
        """Return suggested category name and confidence score (0.0 - 1.0)."""
        haystack = f"{title} {merchant}".lower().strip()
        if not haystack:
            return {"category": "Miscellaneous" if transaction_type == "expense" else "Other Income", "confidence": 0.0, "matched_keyword": None}

        # Custom rules take highest priority
        for category_name, keywords in self.custom_rules.items():
            for kw in keywords:
                if kw.lower() in haystack:
                    return {"category": category_name, "confidence": 0.95, "matched_keyword": kw}

        rules = DEFAULT_INCOME_RULES if transaction_type == "income" else DEFAULT_EXPENSE_RULES
        for category_name, keywords in rules.items():
            for kw in keywords:
                if kw in haystack:
                    return {"category": category_name, "confidence": 0.85, "matched_keyword": kw}

        fallback = "Other Income" if transaction_type == "income" else "Miscellaneous"
        return {"category": fallback, "confidence": 0.25, "matched_keyword": None}
