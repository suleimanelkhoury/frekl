"""Excel import service — parse .xlsx files and create budgets from them.

Supports the personal monthly budget template, which has a two-column-block
layout:

  - Column A: instruction text (ignored)
  - Left block:  label=col B, SOLL (projected)=col C, IST (actual)=col D
  - Right block: label=col G, SOLL (projected)=col H, IST (actual)=col I
  - Income: labels in col C, values in col E, split into SOLL rows (4-5)
            and IST rows (8-9)

Category headers are known category names ("Wohnen"/"Housing", …) or rows
that carry the template's sub-header trio in the SOLL column; the original
template also writes them UPPERCASE (WOHNEN, TRANSPORT, …), which is
detected as an uppercase label without numbers. Header rows are followed by
sub-headers ("Geschätzte Kosten"/"Estimated Cost", "Tatsächl. Kosten"/
"Actual Cost", "Unterschied"/"Difference"). Subtotal rows ("Zwischensumme"/
"Subtotal", "Monatliches Gsmt.einkommen"/"Total Monthly Income") are
skipped — the importer tolerates every label language the exporter writes
(see excel_layout.EXPORT_LABELS).

Also supports a simpler single-block layout (Label | SOLL | IST in the first
three columns) as a fallback.
"""

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.exceptions import ConflictError
from app.models.budget import Budget
from app.models.category import Category
from app.models.user import User
from app.services.budget_content import (
    BudgetContent,
    CategoryDraft,
    IncomeDraft,
    ItemDraft,
    add_budget_content,
    assert_month_available,
    create_budget,
)
from app.services.excel_layout import (
    CATEGORY_NAME_TRANSLATIONS,
    EXPORT_LABELS,
    month_number_from_name,
)

# Known category names from the spec — used to detect category header rows.
# Matching is case-insensitive. These are the *top-level* category headers
# from the personal budget template (the original writes them UPPERCASE,
# our exports in Title Case). Item-level labels like "Lebensmittel" are NOT
# here — they're items.
KNOWN_CATEGORIES = {
    "wohnen",
    "transport",
    "essen",
    "entertainment",
    "versicherung",
    "investitionen",
    "haustiere",
    "geschenke",
    "persönliche pflege",
    "personal care",
    "legal",
    "bank konto",
    "bank",
    "steuer",
    "steuern",
    # English names of the translated fixed categories (English exports
    # write "Housing", "Food", … — see excel_layout's
    # CATEGORY_NAME_TRANSLATIONS).
} | {name.lower() for name in CATEGORY_NAME_TRANSLATIONS.values()}

# Known income labels (case-insensitive)
INCOME_LABELS = {
    "einkommen",
    "income",
    "extra",
    "gehalt",
    "salary",
    "nebeneinkunft",
    "nettoeinkommen",
    "netto",
    "brutto",
    "zusatzeinkommen",
    "zusätzliches einkommen",
}

# Labels that indicate a subtotal/total row to skip
SUBTOTAL_LABELS = {
    "zwischensumme",
    "gesamt",
    "gesamtkosten",
    "total",
    "summe",
    "subtotal",
    "balance",
    "bilanz",
    "ergebnis",
    "überschuss",
    "defizit",
    "monatliches gsmt.einkommen",
    "monatliches gesamt.einkommen",
    "monatliches gesamteinkommen",
}

# Sub-header labels that appear on category header rows: every export
# language's trio (anchored on excel_layout's label table) plus
# tolerated spellings found in older templates.
SUB_HEADER_LABELS = {
    header.lower()
    for labels in EXPORT_LABELS.values()
    for header in labels.category_headers
} | {
    "tatsächliche kosten",
    "estimated cost",
    "actual cost",
    "difference",
}

# Labels that indicate a subtotal/total row to skip. The monthly-income
# total label of every export language is derived from the label table,
# so the importer always recognizes what the exporter writes.
SUBTOTAL_LABELS = {
    "zwischensumme",
    "gesamt",
    "gesamtkosten",
    "total",
    "summe",
    "subtotal",
    "balance",
    "bilanz",
    "ergebnis",
    "überschuss",
    "defizit",
    # Tolerated spellings of the template's merged income total row.
    "monatliches gesamt.einkommen",
    "monatliches gesamteinkommen",
} | {labels.monthly_income_total_label.lower() for labels in EXPORT_LABELS.values()}

# Instructional / header keywords to skip: language-independent basics
# plus every export language's structural labels (income section
# headers, totals boxes, and the balance boxes' first lines — the full
# balance labels contain a newline and are skipped by the newline rule
# in _is_skip_label anyway).
SKIP_LABELS = {
    "label",
    "bezeichnung",
    "name",
    "kategorie",
    "item",
    "soll",
    "ist",
    "beschreibung",
    "posten",
}
for _labels in EXPORT_LABELS.values():
    SKIP_LABELS.update(
        (
            _labels.soll_income_header.lower(),
            _labels.ist_income_header.lower(),
            *(label.lower() for label in _labels.total_labels),
            *(label.split("\n")[0].strip().lower() for label in _labels.balance_labels),
        )
    )


def _to_decimal(value: object) -> Decimal:
    """Safely convert a cell value to Decimal, returning 0 for blanks/errors."""
    if value is None:
        return Decimal("0")
    if isinstance(value, int | float | Decimal):
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            # Handle German number format: "1.234,56" → "1234.56"
            cleaned = value.strip().replace(".", "").replace(",", ".")
            # Strip currency symbols and spaces
            cleaned = cleaned.replace("€", "").replace("EUR", "").strip()
            return Decimal(cleaned)
        except InvalidOperation:
            return Decimal("0")
    return Decimal("0")


def _clean_label(value: object) -> str:
    """Extract a cleaned label string from a cell value."""
    if value is None:
        return ""
    return str(value).strip()


def _is_category_header(label: str) -> bool:
    """Check if a row label matches a known category name (case-insensitive)."""
    return label.strip().lower() in KNOWN_CATEGORIES


def _is_income_label(label: str) -> bool:
    """Check if a row label matches a known income label (case-insensitive)."""
    return label.strip().lower() in INCOME_LABELS


def _is_subtotal(label: str) -> bool:
    """Check if a row is a subtotal/total row."""
    return label.strip().lower() in SUBTOTAL_LABELS


def _is_sub_header(label: str) -> bool:
    """Check if a row is a sub-header (Geschätzte Kosten, etc.)."""
    return label.strip().lower() in SUB_HEADER_LABELS


def _is_skip_label(label: str) -> bool:
    """Check if a row should be skipped (instructions, headers, totals)."""
    lower = label.strip().lower()
    if lower in SKIP_LABELS:
        return True
    # Skip long instruction sentences (column A in the template)
    if len(label) > 60:
        return True
    # Skip labels with newlines (e.g. "SOLL BALANCE \n(...)")
    if "\n" in label:
        return True
    return False


def _row_has_numbers(ws: object, row: int, soll_col: int, ist_col: int) -> bool:
    """Check if a row has any non-zero numeric value in the SOLL or IST columns."""
    soll = _to_decimal(ws.cell(row=row, column=soll_col).value)  # type: ignore[attr-defined]
    ist = _to_decimal(ws.cell(row=row, column=ist_col).value)  # type: ignore[attr-defined]
    return soll != Decimal("0") or ist != Decimal("0")


def _detect_layout(ws: object) -> list[tuple[int, int, int]]:
    """Detect the column blocks in the sheet.

    Returns a list of (label_col, soll_col, ist_col) tuples — one per
    side-by-side block. The personal budget template has two blocks:
      - Left:  (2, 3, 4)   → B, C, D
      - Right: (7, 8, 9)   → G, H, I

    Falls back to a single block (1, 2, 3) if no headers are found.
    """
    blocks: list[tuple[int, int, int]] = []
    # Scan the first 15 rows for "Geschätzte Kosten" / "Tatsächl. Kosten" pairs
    for r in range(1, 16):
        for c in range(1, (ws.max_column or 15) + 1):  # type: ignore[attr-defined]
            val = _clean_label(ws.cell(row=r, column=c).value)  # type: ignore[attr-defined]
            if val.lower() in (
                "geschätzte kosten",
                "estimated cost",
                "soll",
                "projected",
            ):
                # Found a SOLL column — check the next column for IST
                next_val = _clean_label(
                    ws.cell(row=r, column=c + 1).value  # type: ignore[attr-defined]
                )
                if next_val.lower() in (
                    "tatsächl. kosten",
                    "tatsächliche kosten",
                    "ist",
                    "actual",
                    "actual cost",
                ):
                    # Label column is one to the left
                    label_col = c - 1
                    if label_col >= 1:
                        blocks.append((label_col, c, c + 1))

    # Deduplicate (in case the same block is detected on multiple rows)
    seen: set[tuple[int, int, int]] = set()
    unique_blocks: list[tuple[int, int, int]] = []
    for b in blocks:
        if b not in seen:
            seen.add(b)
            unique_blocks.append(b)

    # Fallback: single block in columns 1/2/3
    if not unique_blocks:
        unique_blocks = [(1, 2, 3)]

    return unique_blocks


def _detect_income_layout(ws: object, max_row: int) -> tuple[int, int, int, int] | None:
    """Detect the income section layout.

    The personal budget template puts income labels in column C with values
    in column E, split into SOLL rows (4-5) and IST rows (8-9).

    Returns (label_col, value_col, soll_start_row, ist_start_row) or None.
    Only returns a layout when the two-block template structure is detected
    (i.e. the value column is different from the SOLL/IST columns used by
    the simple block layout).

    The section is anchored on any known income label (Einkommen, Gehalt,
    Extra, … — the exporter writes the budget's real labels, which are not
    necessarily "Einkommen"). The SOLL block starts at the first match; the
    IST block starts at the first match at least 3 rows below with the same
    label/value columns — the SOLL block's own second row sits directly
    below its start and is thereby excluded.
    """
    hits: list[tuple[int, int, int]] = []  # (row, label_col, value_col)
    for r in range(1, min(max_row + 1, 20)):
        for c in range(1, 6):
            val = _clean_label(ws.cell(row=r, column=c).value)  # type: ignore[attr-defined]
            if val.lower() not in INCOME_LABELS:
                continue
            # Check if there's a number a couple columns to the right
            for vc in range(c + 1, c + 4):
                cell_val = ws.cell(row=r, column=vc).value  # type: ignore[attr-defined]
                if isinstance(cell_val, int | float) and cell_val != 0:
                    # Only use this layout if the value column is at least
                    # 2 columns away from the label (template style).
                    # In the simple layout, SOLL is in label_col+1.
                    if vc <= c + 1:
                        continue
                    hits.append((r, c, vc))
                    break
    if not hits:
        return None
    soll_row, label_col, value_col = hits[0]
    for row, col, vc in hits[1:]:
        if col == label_col and vc == value_col and row >= soll_row + 3:
            return (label_col, value_col, soll_row, row)
    # No separate IST block — not the template layout, fall back to the
    # simple block parser.
    return None


def _parse_income_from_template(
    ws: object,
    layout: tuple[int, int, int, int],
) -> list[IncomeDraft]:
    """Parse income from the personal budget template layout.

    The template has SOLL income rows and IST income rows separately.
    We match them by label (Einkommen, Extra) and merge into a single
    draft with projected_amount from SOLL and actual_amount from IST.
    """
    label_col, value_col, soll_start, ist_start = layout
    income_map: dict[str, IncomeDraft] = {}

    def read_rows(start_row: int, *, field: str) -> None:
        """Read income rows starting at start_row into income_map.

        The block ends at its "Monatliches Gsmt.einkommen" total row —
        reading stops there so the window can never reach the following
        section's labels (e.g. the IST block sitting directly below the
        SOLL block with one blank row in between).
        """
        for r in range(start_row, min(start_row + 5, (ws.max_row or 0) + 1)):  # type: ignore[attr-defined]
            label = _clean_label(ws.cell(row=r, column=label_col).value)  # type: ignore[attr-defined]
            if not label or _is_skip_label(label):
                continue
            if _is_subtotal(label):
                break
            if not _is_income_label(label):
                continue
            amount = _to_decimal(ws.cell(row=r, column=value_col).value)  # type: ignore[attr-defined]
            entry = income_map.get(label)
            if entry is None:
                entry = IncomeDraft(label=label)
                income_map[label] = entry
            setattr(entry, field, amount)

    # SOLL rows fill projected_amount; IST rows fill actual_amount
    read_rows(soll_start, field="projected_amount")
    read_rows(ist_start, field="actual_amount")

    return list(income_map.values())


def _validate_zip_safety(file_bytes: bytes) -> None:
    """Reject files whose decompressed content is too large (zip bombs).

    An .xlsx file is a zip archive; a few compressed kilobytes can expand
    to gigabytes when opened. Inspect the central directory (cheap — no
    decompression happens) before hand-off to openpyxl.

    Raises:
        ValueError: If the file is not a zip archive or exceeds the
            configured uncompressed-size / entry-count limits.
    """
    try:
        with ZipFile(BytesIO(file_bytes)) as zf:
            infos = zf.infolist()
            if len(infos) > settings.MAX_ZIP_ENTRIES:
                raise ValueError(
                    "Excel file contains too many archive entries "
                    f"({len(infos)}; maximum {settings.MAX_ZIP_ENTRIES})."
                )
            total_uncompressed = sum(info.file_size for info in infos)
            if total_uncompressed > settings.MAX_UNCOMPRESSED_BYTES:
                raise ValueError(
                    "Excel file is too large when decompressed "
                    f"({total_uncompressed // (1024 * 1024)} MB; maximum "
                    f"{settings.MAX_UNCOMPRESSED_BYTES // (1024 * 1024)} MB)."
                )
    except BadZipFile as exc:
        raise ValueError(f"Not a valid .xlsx file: {exc}") from exc


def parse_excel_and_create_budget(
    file_bytes: bytes,
    user: User,
    db: Session,
) -> tuple[Budget, int, int, int]:
    """Parse an Excel file and create a budget with all its data.

    Args:
        file_bytes: The raw bytes of the .xlsx file.
        user: The user who will own the created budget.
        db: The database session.

    Returns:
        A tuple of (budget, categories_count, income_count, items_count).

    Raises:
        ValueError: If the file cannot be parsed or has no valid data.
    """
    _validate_zip_safety(file_bytes)

    try:
        wb = load_workbook(BytesIO(file_bytes), data_only=True)
    except Exception as exc:
        raise ValueError(f"Could not read Excel file: {exc}") from exc

    # Always prefer the "BUDGET" sheet over whichever sheet happens to be
    # active. The workbook's two-column-block template stores the parseable
    # data on the "BUDGET" sheet, while "DIAGRAMME" is a small chart sheet
    # (Category | Subcategory | Cost). If the file was last saved with the
    # "DIAGRAMME" tab selected, wb.active points to the wrong sheet and the
    # import silently yields 0 categories / 0 income / 0 items.
    ws = None
    for sheet in wb.worksheets:
        name = (sheet.title or "").strip().upper()
        if name == "BUDGET" or "BUDGET" in name:
            ws = sheet
            break
    if ws is None:
        ws = wb.active
    if ws is None:
        raise ValueError("Excel file has no worksheets.")

    max_row = ws.max_row or 0
    max_column = ws.max_column or 0

    # Cap the sheet dimensions before iterating — a huge sheet would tie
    # up a worker for minutes even with a size-limited upload.
    if max_row > settings.MAX_EXCEL_ROWS:
        raise ValueError(
            f"Excel file has too many rows ({max_row}; maximum "
            f"{settings.MAX_EXCEL_ROWS})."
        )
    if max_column > settings.MAX_EXCEL_COLUMNS:
        raise ValueError(
            f"Excel file has too many columns ({max_column}; maximum "
            f"{settings.MAX_EXCEL_COLUMNS})."
        )

    # ── Detect the sheet title text ───────────
    # The template puts a title like "JANUAR 2026 BUDGET" in B2. It is
    # NOT stored — budgets are identified by month/year — but it is
    # parsed for the month/year and skipped as a data row. Fall back to
    # the sheet name (simple layout uses sheet name as title).
    sheet_title = ""
    for r in range(1, min(max_row + 1, 5)):
        for c in range(1, 6):
            raw = ws.cell(row=r, column=c).value
            if not isinstance(raw, str):
                continue  # Skip numbers, dates, etc.
            val = _clean_label(raw)
            if not val or _is_skip_label(val) or _is_category_header(val):
                continue
            # Title-like: contains a year, or is all-caps with "BUDGET"
            if ("BUDGET" in val.upper() and len(val) < 60) or any(
                word.isdigit() and 1900 <= int(word) <= 2100
                for word in val.split()
                if word.isdigit()
            ):
                sheet_title = val
                break
        if sheet_title:
            break

    # Fall back to the sheet name (simple layout sets ws.title to the budget title)
    if not sheet_title:
        ws_sheet_title = ws.title.strip() if ws.title else ""
        if ws_sheet_title and not _is_skip_label(ws_sheet_title):
            sheet_title = ws_sheet_title

    if not sheet_title:
        sheet_title = "Imported Budget"

    month, year = _parse_title_for_date(sheet_title)

    # ── Parse the content (income + categories/items) ──
    blocks = _detect_layout(ws)

    # ── Parse income ───────────────────────────
    incomes: list[IncomeDraft] = []
    income_layout = _detect_income_layout(ws, max_row)
    if income_layout is not None:
        incomes = _parse_income_from_template(ws, income_layout)
    else:
        # Fallback: income in the first block's label/SOLL/IST columns
        label_col, soll_col, ist_col = blocks[0]
        for r in range(1, max_row + 1):
            label = _clean_label(ws.cell(row=r, column=label_col).value)
            if not label or _is_skip_label(label) or _is_subtotal(label):
                continue
            if _is_income_label(label):
                incomes.append(
                    IncomeDraft(
                        label=label,
                        projected_amount=_to_decimal(
                            ws.cell(row=r, column=soll_col).value
                        ),
                        actual_amount=_to_decimal(ws.cell(row=r, column=ist_col).value),
                    )
                )

    # ── Parse categories and items ─────────────
    categories: list[CategoryDraft] = []
    items_count = 0

    for label_col, soll_col, ist_col in blocks:
        current_category: CategoryDraft | None = None

        for r in range(1, max_row + 1):
            label = _clean_label(ws.cell(row=r, column=label_col).value)

            if not label:
                continue

            # Skip instruction text, headers, subtotals, sub-headers, income
            if (
                _is_skip_label(label)
                or _is_subtotal(label)
                or _is_sub_header(label)
                or _is_income_label(label)
            ):
                continue

            # ── Category header ──────────────────
            # Known category name, OR a row that carries the template's
            # sub-header trio in its SOLL column (our exports write the
            # name in Title Case, so casing alone can't identify the
            # header row — the sub-headers next to the name can), OR an
            # uppercase label with no numbers (the original template
            # uses UPPERCASE names like "WOHNEN").
            # Exclude the sheet title and labels containing "BUDGET".
            if label.upper() == sheet_title.upper() or "BUDGET" in label.upper():
                continue
            is_structural = _is_sub_header(
                _clean_label(ws.cell(row=r, column=soll_col).value)
            )
            is_known = _is_category_header(label)
            is_uppercase = (
                label == label.upper()
                and len(label) <= 40
                and any(c.isalpha() for c in label)
                and not _row_has_numbers(ws, r, soll_col, ist_col)
            )
            if is_structural or is_known or is_uppercase:
                # Avoid duplicate categories across blocks
                current_category = next(
                    (cat for cat in categories if cat.name.lower() == label.lower()),
                    None,
                )
                if current_category is None:
                    current_category = CategoryDraft(
                        name=label.title(),  # Normalize to Title Case
                        sort_order=len(categories),
                    )
                    categories.append(current_category)
                continue

            # ── Expense item ─────────────────────
            if current_category is not None:
                projected = _to_decimal(ws.cell(row=r, column=soll_col).value)
                actual = _to_decimal(ws.cell(row=r, column=ist_col).value)
                # Only add items that have a label and at least one number
                if projected != Decimal("0") or actual != Decimal("0"):
                    current_category.items.append(
                        ItemDraft(
                            label=label,
                            projected_cost=projected,
                            actual_cost=actual,
                        )
                    )
                    items_count += 1

    content = BudgetContent(incomes=incomes, categories=categories)

    # ── Validate ──────────────────────────────
    if not categories and not incomes:
        raise ValueError(
            "No valid budget data found in the Excel file. "
            "Expected categories (Wohnen, Transport, etc.) and/or income rows."
        )

    # ── Duplicate detection ───────────────────
    # Refuse the import if a budget with the exact same content (month,
    # year, incomes, categories, items) already exists for this user.
    _assert_not_duplicate(month, year, content, user, db)

    # ── Persist via the shared budget-content writer ──
    budget = create_budget(db, user_id=user.id, month=month, year=year)
    add_budget_content(db, budget, content)

    db.commit()
    db.refresh(budget)

    return budget, len(categories), len(incomes), items_count


def _parse_title_for_date(title: str) -> tuple[int, int]:
    """Extract (month, year) from a title like 'Juli 2026'.

    German month names set the month, a four-digit year in range sets
    the year; anything unrecognized keeps the defaults (January 2026).
    """
    month = 1  # Default; overridden by month names in the title
    year = 2026
    for part in title.lower().split():
        parsed_month = month_number_from_name(part)
        if parsed_month is not None:
            month = parsed_month
        elif part.isdigit() and 1900 <= int(part) <= 2100:
            year = int(part)
    return month, year


def _normalize_amount(value: Decimal) -> str:
    """Normalize a Decimal to a canonical string for fingerprinting."""
    return f"{value.quantize(Decimal('0.01'))}"


def _amount_entries(rows: Iterable) -> list[dict[str, str]]:
    """Normalize rows (drafts or ORM objects) to {label, projected, actual} dicts.

    Works for both income rows (``projected_amount``/``actual_amount``)
    and expense items (``projected_cost``/``actual_cost``) because drafts
    and models share the same attribute names.
    """
    return [
        {
            "label": row.label,
            "projected": _normalize_amount(
                row.projected_amount
                if hasattr(row, "projected_amount")
                else row.projected_cost
            ),
            "actual": _normalize_amount(
                row.actual_amount if hasattr(row, "actual_amount") else row.actual_cost
            ),
        }
        for row in rows
    ]


def _budget_fingerprint(
    month: int,
    year: int,
    incomes: list[dict[str, str]],
    categories_items: list[tuple[str, list[dict[str, str]]]],
) -> str:
    """Compute a deterministic fingerprint for a budget's content.

    Two budgets are considered duplicates when their month, year,
    incomes, categories, and expense items (with amounts) all match.
    """
    h = sha256()

    def feed(s: str) -> None:
        h.update(s.encode("utf-8"))
        h.update(b"\x1e")  # record separator

    feed(str(month))
    feed(str(year))

    for income in sorted(incomes, key=lambda i: i["label"]):
        feed(income["label"])
        feed(income["projected"])
        feed(income["actual"])

    for cat_name, items in sorted(categories_items, key=lambda c: c[0]):
        feed(cat_name)
        for item in sorted(items, key=lambda i: i["label"]):
            feed(item["label"])
            feed(item["projected"])
            feed(item["actual"])

    return h.hexdigest()


def _existing_budget_fingerprints(
    db: Session, user: User, month: int, year: int
) -> dict[int, str]:
    """Return {budget_id: fingerprint} for candidate budgets of `user`.

    The fingerprint includes the exact month and year, so an exact duplicate
    necessarily has the same month/year. Pre-filtering on those keeps this
    O(same-month budgets) instead of O(all budgets) — no need to load and
    hash the user's entire history on every import.
    """
    budgets = list(
        db.scalars(
            select(Budget)
            .where(
                Budget.user_id == user.id,
                Budget.month == month,
                Budget.year == year,
            )
            .options(
                # Eager-load categories/items/incomes so we can fingerprint them
                selectinload(Budget.categories).selectinload(Category.items),
                selectinload(Budget.incomes),
            )
        )
    )

    result: dict[int, str] = {}
    for b in budgets:
        cats_items = [
            (cat.name, _amount_entries(cat.items or []))
            for cat in sorted(b.categories or [], key=lambda c: c.name.lower())
        ]
        result[b.id] = _budget_fingerprint(
            b.month,
            b.year,
            _amount_entries(b.incomes or []),
            cats_items,
        )
    return result


def _content_fingerprint(month: int, year: int, content: BudgetContent) -> str:
    """Compute the fingerprint of a freshly-parsed (unpersisted) import."""
    cats_items = [
        (category.name, _amount_entries(category.items))
        for category in content.categories
    ]
    return _budget_fingerprint(
        month, year, _amount_entries(content.incomes), cats_items
    )


def _assert_not_duplicate(
    month: int,
    year: int,
    content: BudgetContent,
    user: User,
    db: Session,
) -> None:
    """Reject an import for a month the user already has a budget for.

    A budget is identified by its (month, year): an identical re-import
    keeps the specific "already imported" message, while different
    content for an occupied month raises the generic month-exists
    ConflictError from ``assert_month_available``.
    """
    incoming = _content_fingerprint(month, year, content)
    for _budget_id, existing in _existing_budget_fingerprints(
        db, user, month, year
    ).items():
        if existing == incoming:
            raise ConflictError(
                detail_en=(
                    "This Excel file has already been imported (a budget with "
                    "the exact same data already exists)."
                ),
                detail_de=(
                    "Diese Excel-Datei wurde bereits importiert (ein Budget mit "
                    "den exakt gleichen Daten existiert bereits)."
                ),
            )
    assert_month_available(db, user_id=user.id, month=month, year=year)
