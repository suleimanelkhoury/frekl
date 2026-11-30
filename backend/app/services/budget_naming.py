"""Derived budget naming — every budget name comes from month and year.

Budgets have no stored title: ``(month, year)`` is the identity, and
this module is the single place that knows how the name is derived from
it. Two forms exist, mirroring the two places a name is needed:

- :func:`display_name` — the localized, human-readable name
  ("Dezember 2026" / "December 2026"). Used where the backend must
  produce a name itself (the export download filename); the frontend
  derives the same name client-side via ``formatMonthYear``.
- :func:`search_text` — the language-independent match text for the
  global search: the month name in BOTH UI languages plus the year
  ("dezember 2026 december 2026"), so a needle in either language —
  or just a year — finds the budget.

Month names come from the export label tables (excel_layout), which
carry both languages' calendars for the sheet titles.
"""

from app.services.excel_layout import labels_for


def month_name(month: int, lang: str) -> str:
    """The month's name in the given UI language (Title Case, "Dezember")."""
    return labels_for(lang).month_names[month - 1]


def display_name(month: int, year: int, lang: str) -> str:
    """Localized display name for a budget ("Dezember 2026")."""
    return f"{month_name(month, lang)} {year}"


def search_text(month: int, year: int) -> str:
    """Lowercased searchable text for a budget, both UI languages.

    "dezember 2026 december 2026" — matching is a substring check, so
    "dez", "Dezember", "December", "ember", and "2026" all find the
    same December budget.
    """
    return (
        f"{month_name(month, 'de')} {year} {month_name(month, 'en')} {year}"
    ).lower()
