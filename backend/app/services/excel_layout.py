"""Shared Excel layout constants — the export ↔ import contract.

The import parser and the exporter must agree on the sheet layout: the
two side-by-side category blocks, the income section rows, and the
German header/subtotal labels. Keeping the canonical data here means a
spelling fix or a layout change only has to happen once — and the two
sides can never drift apart.
"""

GERMAN_MONTH_NAMES = [
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
]

# Column positions of the two side-by-side category blocks
# (label, SOLL, IST, difference).
LEFT_BLOCK: tuple[int, int, int, int] = (2, 3, 4, 5)    # B, C, D, E
RIGHT_BLOCK: tuple[int, int, int, int] = (7, 8, 9, 10)  # G, H, I, J

# Fixed income-section rows (SOLL block starts at row 4, IST at row 8).
SOLL_INCOME_HEADER_ROW = 4
IST_INCOME_HEADER_ROW = 8

# First row of the category blocks.
CATEGORY_START_ROW = 12

# Sub-header labels written on category header rows (SOLL/IST/diff columns).
CATEGORY_HEADERS: tuple[str, str, str] = (
    "Geschätzte Kosten",
    "Tatsächl. Kosten",
    "Unterschied",
)

# Label of the per-category subtotal row.
SUBTOTAL_LABEL = "Zwischensumme"

# Label of the merged "monthly income total" cells below the income rows.
MONTHLY_INCOME_TOTAL_LABEL = "Monatliches Gsmt.einkommen"


def german_month_number(name: str) -> int | None:
    """Return 1–12 for a (case-insensitive) German month name, else None."""
    lowered = name.strip().lower()
    for index, month_name in enumerate(GERMAN_MONTH_NAMES):
        if lowered == month_name.lower():
            return index + 1
    return None
