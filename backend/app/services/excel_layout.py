"""Shared Excel layout constants — the export ↔ import contract.

The import parser and the exporter must agree on the sheet layout: the
two side-by-side category blocks, the income section rows, and the
header/subtotal labels. Keeping the canonical data here means a
spelling fix or a layout change only has to happen once — and the two
sides can never drift apart.

The fixed labels are bilingual: the export follows the UI language
(the frontend sends Accept-Language on every request). The label table
below is the single source for both the exporter's strings and the
importer's tolerant label sets, so files round-trip no matter which
language produced them.
"""

from dataclasses import dataclass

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

ENGLISH_MONTH_NAMES = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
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

# English → German display translations for the template's fixed
# category names. Stored category names are English-canonical; the
# German UI and the German export display the German counterpart.
# Categories outside this table are shown as-is — the user's own
# naming always wins (item labels follow the same rule via the label
# translation dictionary). Keys are lowercase English; the German
# exporter looks the display name up by the stored category name.
CATEGORY_NAME_TRANSLATIONS: dict[str, str] = {
    "housing": "Wohnen",
    "transportation": "Transport",
    "food": "Essen",
    "insurance": "Versicherung",
    "investments": "Investitionen",
    "pets": "Haustiere",
    "gifts": "Geschenke",
    "personal care": "Persönliche Pflege",
    "bank account": "Bankkonto",
    "bank": "Bank",
    "taxes": "Steuern",
    "groceries": "Lebensmittel",
    "leisure": "Freizeit",
    "health": "Gesundheit",
    "donations": "Spenden",
    "education": "Bildung",
}


@dataclass(frozen=True)
class ExportLabels:
    """Every fixed string the exporter writes, for one UI language.

    User data (category/item/income names) is never translated — only
    the structural labels around it.
    """

    month_names: tuple[str, ...]
    # Sub-headers on each category header row (SOLL/IST/diff columns).
    category_headers: tuple[str, str, str]
    # Label of the per-category subtotal row.
    subtotal_label: str
    # Label of the merged "monthly income total" cells below the income rows.
    monthly_income_total_label: str
    # Income section headers (merged B-column cells).
    soll_income_header: str
    ist_income_header: str
    # Right-side balance boxes (SOLL/IST BALANCE + difference), each with
    # a "\n" subtitle line.
    balance_labels: tuple[str, str, str]
    # Grand totals below the category blocks.
    total_labels: tuple[str, str, str]
    # Display translations for the template's fixed category names
    # (lowercase stored name → display name); the German export carries
    # them (stored names are English-canonical), the English export is
    # empty — stored names are already English.
    category_translations: dict[str, str]


GERMAN_LABELS = ExportLabels(
    month_names=tuple(GERMAN_MONTH_NAMES),
    category_headers=("Geschätzte Kosten", "Tatsächl. Kosten", "Unterschied"),
    subtotal_label="Zwischensumme",
    monthly_income_total_label="Monatliches Gsmt.einkommen",
    soll_income_header="SOLL MONATLICHES EINKOMMEN",
    ist_income_header="IST MONATLICHES EINKOMMEN",
    balance_labels=(
        "SOLL BALANCE \n(Soll Einnahmen minus Ausgaben)",
        "IST BALANCE \n(Ist Einnahmen minus Ausgaben)",
        "UNTERSCHIED \n(Ist minus soll)",
    ),
    total_labels=("SOLL GESAMTKOSTEN", "IST GESAMTKOSTEN", "GESAMTUNTERSCHIED"),
    category_translations=CATEGORY_NAME_TRANSLATIONS,
)

ENGLISH_LABELS = ExportLabels(
    month_names=tuple(ENGLISH_MONTH_NAMES),
    category_headers=("Estimated Cost", "Actual Cost", "Difference"),
    subtotal_label="Subtotal",
    monthly_income_total_label="Total Monthly Income",
    soll_income_header="PROJECTED MONTHLY INCOME",
    ist_income_header="ACTUAL MONTHLY INCOME",
    balance_labels=(
        "PROJECTED BALANCE \n(Projected income minus expenses)",
        "ACTUAL BALANCE \n(Actual income minus expenses)",
        "DIFFERENCE \n(Actual minus projected)",
    ),
    total_labels=("TOTAL PROJECTED COSTS", "TOTAL ACTUAL COSTS", "TOTAL DIFFERENCE"),
    category_translations={},
)

EXPORT_LABELS: dict[str, ExportLabels] = {
    "de": GERMAN_LABELS,
    "en": ENGLISH_LABELS,
}


def labels_for(lang: str) -> ExportLabels:
    """Labels for a language code — English fallback.

    Matches the backend's Accept-Language convention (see
    ``exception_handlers.get_language``): "de" → German, else English.
    """
    return EXPORT_LABELS.get(lang, ENGLISH_LABELS)


# Canonical (German) template labels, kept as named constants because the
# original personal-budget template the importer also accepts files from
# uses exactly these spellings. Derived from GERMAN_LABELS so they can
# never drift from the table.
CATEGORY_HEADERS: tuple[str, str, str] = GERMAN_LABELS.category_headers
SUBTOTAL_LABEL = GERMAN_LABELS.subtotal_label
MONTHLY_INCOME_TOTAL_LABEL = GERMAN_LABELS.monthly_income_total_label


def month_number_from_name(name: str) -> int | None:
    """Return 1–12 for a (case-insensitive) German or English month
    name, else None.

    Exports may carry either language's title ("JULI 2026 BUDGET" or
    "JULY 2026 BUDGET"), so the importer's date parsing accepts both.
    """
    lowered = name.strip().lower()
    for names in (GERMAN_MONTH_NAMES, ENGLISH_MONTH_NAMES):
        for index, month_name in enumerate(names):
            if lowered == month_name.lower():
                return index + 1
    return None
