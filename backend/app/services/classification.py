"""Domain classifiers — which rows and categories mean what.

The money model rests on a handful of name-based classifications. They
live here (public names) so every service reads the same rules from one
place — previously they were private helpers in ``summary``/``prefill``
that other modules imported across module boundaries:

- :func:`is_investment_category` — a category that holds portfolio
  investments ("Investitionen"). Used by the yearly comparison and the
  investments overview.
- :func:`is_salary_label` — an income row that is actual earned salary
  ("Einkommen"/"Gehalt") vs. the carryover and side income. Used by the
  budget summary, the yearly comparison, and the prefill.
- :func:`is_extra_label` — the carryover income row ("Extra") whose SOLL
  is the previous month's actual balance. Used by the prefill, which
  must never average or copy it.

All matches are case-insensitive via :func:`simple_label` — same
normalization as every cross-budget aggregation.
"""

from app.services.labels import simple_label

# Income labels classified as salary (Gehalt) rather than extra income.
# In the imported template, "Einkommen" is the actual salary while
# "Extra" holds the carryover (SOLL) and additional income like
# cashback, interest, work refunds, and tax refunds (IST).
_SALARY_LABELS = {
    "einkommen",
    "income",
    "gehalt",
    "salary",
    "brutto",
    "netto",
    "nettoeinkommen",
    "bruttogehalt",
    "nettogehalt",
}

# Category names that represent investments. The imported template's
# "Investitionen" category holds the amounts the user put into their
# portfolio (MSCI World, MSCI Emerging Market, BYD, …).
_INVESTMENT_CATEGORIES = {"investitionen", "investments"}


def is_salary_label(label: str) -> bool:
    """True if an income row is earned salary (Gehalt), not carryover."""
    return simple_label(label) in _SALARY_LABELS


def is_extra_label(label: str) -> bool:
    """True if an income row is the carryover row ("Extra")."""
    return simple_label(label) == "extra"


def is_investment_category(name: str) -> bool:
    """True if a category represents investments (Investitionen)."""
    return simple_label(name) in _INVESTMENT_CATEGORIES
