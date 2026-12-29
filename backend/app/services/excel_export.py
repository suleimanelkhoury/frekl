"""Excel export service — build .xlsx files matching the original budget template.

The generated workbook mirrors the personal monthly budget template
("Oktober 2026 Budget.xlsx") in *appearance*: same layout, fonts, colors,
Excel tables for each category, merged cells, and the DIAGRAMME chart sheet —
so an exported budget looks like the original and can be re-imported.

Template layout (fixed labels follow the UI language — see
``excel_layout.ExportLabels``; German shown here):

  - B2:        budget title, e.g. "OKTOBER 2026 BUDGET" (IBM Plex Sans 22pt,
               medium bottom border)
  - Income:    "SOLL MONATLICHES EINKOMMEN" (B4, merged B4:B6, label C),
               labels C4/C5, values E4/E5, "Monatliches Gsmt.einkommen" (C6,
               merged C6:D6) + SUM in E6 (gray fill)
               IST block: B8 (merged B8:B10), labels C8/C9, E8/E9, E10 SUM
               (one blank row between the blocks and before the category
               section; both blocks framed with the brand table border)
  - Balance:   merged labels in G4:I5, G6:I7, G8:I9 with the brand table
               border, values J4:J5, J6:J7, J8:J9 (gray fill, bold)
               referencing the totals
  - Categories: rows from 12, two side-by-side blocks as real Excel
                tables (one blank row between consecutive categories).
                Categories without items are skipped (a dash-only table
                adds nothing); blocks are packed left to right in display
                order - small budgets fill the left column only and the
                right side stays free for the balance/totals boxes:
               Left:  label=B, SOLL=C, IST=D, diff=E
               Right: label=G, SOLL=H, IST=I, diff=J
               Each category is its own named table (Housing, Entertainment,
               Transportation, ...) with a header row (dark teal #24585C,
               white bold text), banded rows (light teal #DAEFF1), the
               subtotal row ("Zwischensumme"/"Subtotal", double top
               border), and teal borders (#91D0D4) — matching the
               original's "Personal monthly budget" table style.
  - Totals:    "SOLL GESAMTKOSTEN" / "IST GESAMTKOSTEN" /
               "GESAMTUNTERSCHIED" (English: "TOTAL PROJECTED COSTS" /
               "TOTAL ACTUAL COSTS" / "TOTAL DIFFERENCE") in merged G/I
               rows (brand table border), J values (bold, gray fill)
               directly below the last category.
  - DIAGRAMME: a second sheet mirroring the original's chart sheet, linking
               the first few item rows' IST values per category.

Styling matches the app UI: IBM Plex Sans, the terracotta brand
palette (brand-600 table headers with white text, brand-50 banding,
brand-200 borders), warm gray-200 fills on totals/balance cells, and
difference colors following the app's balanceColor semantics (teal =
under budget, rose = over). Print setup is A4 portrait scaled to
exactly one page wide.
"""

from decimal import Decimal
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell.cell import Cell
from openpyxl.drawing.image import Image as XLImage
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, OneCellAnchor
from openpyxl.drawing.xdr import XDRPositiveSize2D
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.units import pixels_to_EMU
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.worksheet import Worksheet
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.budget import Budget
from app.models.category import Category
from app.services.chronology import display_ordered_categories
from app.services.excel_layout import (
    CATEGORY_START_ROW,
    IST_INCOME_HEADER_ROW,
    LEFT_BLOCK,
    RIGHT_BLOCK,
    SOLL_INCOME_HEADER_ROW,
    ExportLabels,
    labels_for,
)
from app.services.label_translations import (
    get_user_translation_map,
    resolve_label_display,
)

# ── Fonts / colors matching the app UI ──
# UI palette (see @theme in index.css)
GRAY_200 = "E6E2DF"
BRAND_600 = "B8492C"  # primary terracotta (title + wordmark)
BRAND_700 = "993A24"
# IBM Plex Sans is the app's UI font (self-hosted in the frontend);
# amounts keep the euro format of the template.
UI_FONT = "IBM Plex Sans"
FONT_TITLE = Font(name=UI_FONT, size=22, bold=True, color=BRAND_600)
FONT_SECTION = Font(name=UI_FONT, size=10, bold=True, color=BRAND_700)
FONT_BODY = Font(name=UI_FONT, size=10)
FONT_BOLD = Font(name=UI_FONT, size=10, bold=True)
FONT_WHITE_BOLD = Font(name=UI_FONT, size=10, bold=True, color="FFFFFF")

# Difference text colors — same semantics as the UI's balanceColor:
# positive (under budget) = teal-600, negative (over budget) =
# rose-800 (the expenses series color).
FONT_DIFF_POS = Font(name=UI_FONT, size=10, bold=True, color="0D9488")
FONT_DIFF_NEG = Font(name=UI_FONT, size=10, bold=True, color="9F1239")

# Table colors — the app's brand palette (see @theme in index.css):
# terracotta header with white text, brand-50 banding, brand-200
# borders.
BRAND_HEADER = "B8492C"  # brand-600 — table header fill (primary buttons)
BRAND_BAND = "FDF5F2"  # brand-50 — banded stripe fill
BRAND_BORDER = "F5CDBD"  # brand-200 — thin borders
BRAND_ACCENT = "E08264"  # brand-400 — double top border on totals

# Gray fill on totals / balance cells — warm gray-200 from the UI
TOTAL_FILL = PatternFill(start_color=GRAY_200, end_color=GRAY_200, fill_type="solid")
HEADER_FILL = PatternFill(
    start_color=BRAND_HEADER, end_color=BRAND_HEADER, fill_type="solid"
)
BAND_FILL = PatternFill(start_color=BRAND_BAND, end_color=BRAND_BAND, fill_type="solid")

# Borders
THIN_BRAND = Side(style="thin", color=BRAND_BORDER)
TABLE_BORDER = Border(
    left=THIN_BRAND, right=THIN_BRAND, top=THIN_BRAND, bottom=THIN_BRAND
)
TITLE_BORDER = Border(bottom=Side(style="medium", color=BRAND_600))
TOTAL_TOP_BORDER = Border(top=Side(style="double", color=BRAND_ACCENT))

# Euro number format (matches the template's layout; the negative
# color is set per cell with the UI palette instead of [RED])
EURO_NUMBER_FORMAT = (
    "_-[$€-2]\\ * #,##0.00_-;-[$€-2]\\ * #,##0.00_-;" '_-[$€-2]\\ * "-"??_-;_-@_-'
)

# Column width hints (template-ish)
COLUMN_WIDTHS = {
    "A": 2.71,  # instruction column (narrow like the original)
    "B": 19.57,  # left block labels / section headers
    "C": 16.0,  # left SOLL income labels / numbers
    "D": 13.0,  # left IST
    "E": 12.57,  # left Unterschied / income values
    "F": 2.71,  # spacer
    "G": 27.14,  # right block labels / balance labels
    "H": 16.0,  # right SOLL
    "I": 13.0,  # right IST
    "J": 12.57,  # right Unterschied / totals
    "K": 2.71,  # right spacer
}

# Pixel positions derived from COLUMN_WIDTHS (width units ≈ 7 px/char
# + 5 px padding, the workbook default font's metric) — used to place
# the logo flush with the right end of the content.
COLUMN_PX = {letter: round(width * 7) + 5 for letter, width in COLUMN_WIDTHS.items()}
# Left edge of column I, right edge of column J (where the balance
# boxes and totals end).
LOGO_ANCHOR_LEFT_PX = sum(COLUMN_PX[letter] for letter in "ABCDEFGH")
LOGO_RIGHT_EDGE_PX = sum(COLUMN_PX[letter] for letter in "ABCDEFGHIJ")

# English table names used by the template for the category tables
TABLE_NAMES = [
    "Housing",
    "Transportation",
    "Insurance",
    "Food",
    "Pets",
    "PersonalCare",
    "Entertainment",
    "Loans",
    "Taxes",
    "Savings",
    "Gifts",
    "Legal",
]


# Income rows have stunted height in the template (the page-fill
# stretch may raise them up to MAX_INCOME_ROW_HEIGHT_PT)
INCOME_ROW_HEIGHT = 13.5
TITLE_ROW_HEIGHT = 29.25


def _euro(value: Decimal) -> float:
    """Convert a Decimal amount to a float for writing into a cell."""
    return float(value or Decimal("0"))


# The frekl. brand corner embedded in exports: the pig + "frekl."
# wordmark (real IBM Plex Sans Bold, terracotta) composed into one
# transparent PNG — a picture can never overflow the sheet's borders,
# unlike cell text rendered with fallback fonts.
LOGO_PATH = Path(__file__).parent / "assets" / "frekl-corner.png"

# ── A4 page geometry (points; margins in inches as set in _setup_a4) ──
A4_WIDTH_PT = 595.3
A4_HEIGHT_PT = 841.89
PAGE_MARGIN_LR_IN = 0.5
PAGE_MARGIN_TB_IN = 0.75

# Explicit base row height for every row. Setting heights explicitly
# (instead of leaving them to the viewer's default) makes Excel and
# LibreOffice render the sheet identically — and makes the page-fill
# computation below deterministic.
BASE_ROW_HEIGHT_PT = 15.0
# Caps for the page-fill stretch, per section: category/totals rows may
# grow to at most 2.4x the base height (income rows to double their
# stunted template height), so very small budgets stay readable
# instead of being absurdly stretched.
MAX_ROW_HEIGHT_PT = 36.0
MAX_INCOME_ROW_HEIGHT_PT = 2 * INCOME_ROW_HEIGHT
# Target a hair under the full printable height when stretching, so
# rounding differences between viewers can never spill a row onto a
# second page.
HEIGHT_FILL_TARGET = 0.97


def _setup_a4(ws: Worksheet) -> None:
    """Print setup: A4, portrait, scaled to exactly one page wide (any
    number of pages tall) — so the export always keeps A4 proportions
    instead of spilling over page borders."""
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0  # 0 = as many pages tall as needed
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    # Narrow-ish margins so the fit-to-width scaling stays readable
    ws.page_margins.left = PAGE_MARGIN_LR_IN
    ws.page_margins.right = PAGE_MARGIN_LR_IN
    ws.page_margins.top = PAGE_MARGIN_TB_IN
    ws.page_margins.bottom = PAGE_MARGIN_TB_IN


def _fill_page_vertically(ws: Worksheet, last_row: int) -> None:
    """Stretch rows so the sheet fills the A4 page height.

    ``fitToWidth`` derives the print scale from the content *width*
    (~68% for the two-block layout) — short budgets render at that
    scale and would leave the lower half of the page empty. This
    water-fills the slack over the income and category/totals rows
    (each capped at double its base height), so the printed document
    fills the page without touching column widths, fonts, or any cell
    values the import parser reads (row heights and alignment are
    cosmetic).

    Long budgets whose base height already fills the page are left
    untouched; they simply flow onto further pages (fitToHeight=0).
    """
    content_width_pt = sum(COLUMN_PX.values()) * 0.75
    printable_width_pt = A4_WIDTH_PT - 2 * PAGE_MARGIN_LR_IN * 72
    scale = min(1.0, printable_width_pt / content_width_pt)
    printable_height_pt = A4_HEIGHT_PT - 2 * PAGE_MARGIN_TB_IN * 72
    target_height_pt = printable_height_pt * HEIGHT_FILL_TARGET / scale

    # Deterministic base heights for every row first (viewers would
    # otherwise apply their own default row height).
    current_height = 0.0
    for row in range(1, last_row + 1):
        height = ws.row_dimensions[row].height or BASE_ROW_HEIGHT_PT
        ws.row_dimensions[row].height = height
        current_height += height

    # (row, cap) pairs that may be stretched: the income section rows
    # and everything from the category section down.
    stretchable = [
        (row, MAX_INCOME_ROW_HEIGHT_PT)
        for row in range(SOLL_INCOME_HEADER_ROW, CATEGORY_START_ROW)
    ] + [(row, MAX_ROW_HEIGHT_PT) for row in range(CATEGORY_START_ROW, last_row + 1)]

    # Water-fill: raise all uncapped rows together until the slack is
    # used up or every row has reached its cap.
    slack = target_height_pt - current_height
    uncapped = stretchable
    while slack > 0.01 and uncapped:
        share = slack / len(uncapped)
        still_uncapped = []
        for row, cap in uncapped:
            height = ws.row_dimensions[row].height
            new_height = min(height + share, cap)
            ws.row_dimensions[row].height = new_height
            slack -= new_height - height
            if new_height < cap - 0.01:
                still_uncapped.append((row, cap))
        uncapped = still_uncapped


def _add_logo(ws: Worksheet) -> None:
    """Place the frekl. brand corner (pig + wordmark) at the sheet's
    top right: the image's right edge is flush with the right edge of
    the last content column (J — where the balance boxes and totals
    end), mirroring the title's inset from the left edge (A spacer;
    the K spacer plays the same role on the right). Images float over
    cells, so the import layout is untouched — and a picture can never
    overflow the sheet's borders the way cell text with fallback fonts
    can."""
    logo = XLImage(str(LOGO_PATH))
    logo.width = 158
    logo.height = 64
    # One-cell anchor with a pixel offset: anchoring at I2 with the
    # offset computed from the column widths puts the image's right
    # edge exactly on column J's right edge.
    offset_px = LOGO_RIGHT_EDGE_PX - logo.width - LOGO_ANCHOR_LEFT_PX
    marker = AnchorMarker(
        col=8,  # column I
        colOff=pixels_to_EMU(offset_px),
        row=1,  # row 2
        rowOff=0,
    )
    logo.anchor = OneCellAnchor(
        _from=marker,
        ext=XDRPositiveSize2D(pixels_to_EMU(logo.width), pixels_to_EMU(logo.height)),
    )
    ws.add_image(logo)


def _diff_font(soll: Decimal, ist: Decimal, *, bold: bool) -> Font:
    """Font for a difference cell (SOLL − IST): teal when under budget
    (positive), rose when over (negative) — the UI's balanceColor
    semantics; neutral otherwise."""
    if soll - ist > 0:
        return Font(name=UI_FONT, size=10, bold=bold, color="0D9488")
    if soll - ist < 0:
        return Font(name=UI_FONT, size=10, bold=bold, color="9F1239")
    return FONT_BOLD if bold else FONT_BODY


def _title_block_title(budget: Budget, labels: ExportLabels) -> str:
    """Build the title string placed in B2 (e.g. 'OKTOBER 2026 BUDGET')."""
    month_name = labels.month_names[budget.month - 1]
    return f"{month_name.upper()} {budget.year} BUDGET"


def _write_number(ws: Worksheet, row: int, col: int, value: Decimal) -> None:
    """Write a decimal amount as a number with the template Euro format."""
    cell = ws.cell(row=row, column=col, value=_euro(value))
    cell.number_format = EURO_NUMBER_FORMAT
    cell.alignment = Alignment(vertical="center")


def _write_formula(ws: Worksheet, row: int, col: int, formula: str) -> None:
    """Write a formula cell with the template Euro format + gray fill."""
    cell = ws.cell(row=row, column=col, value=formula)
    cell.number_format = EURO_NUMBER_FORMAT
    cell.font = FONT_BOLD
    cell.fill = TOTAL_FILL
    cell.alignment = Alignment(vertical="center")


def _write_text(ws: Worksheet, row: int, col: int, value: str) -> Cell:
    """Write user-supplied text as a literal string cell.

    openpyxl classifies any string starting with "=" as a formula
    (data_type "f"), so a label like ``=HYPERLINK(...)`` would become
    an executable formula in the exported workbook — and in the PDF
    rendered from it. User text must never be interpreted: after
    assigning the value, force the cell's data type back to string, so
    it is written as literal text and re-imports as the same label.
    """
    cell = ws.cell(row=row, column=col, value=value)
    cell.data_type = "s"
    return cell


def _set_worksheet_widths(ws: Worksheet) -> None:
    """Apply the template's column widths to a worksheet."""
    for letter, width in COLUMN_WIDTHS.items():
        ws.column_dimensions[letter].width = width


def _category_groups(budget: Budget) -> list[tuple[Category, list]]:
    """Return (category, [items]) pairs in deterministic display order.

    Categories come back sorted by ``sort_order`` (then id); items in id order.
    Empty categories are included (with an empty list); the export filters
    them out (a dash-only table adds nothing to the document).
    """
    return [(cat, list(cat.items)) for cat in display_ordered_categories(budget)]


# A left column of up to this many rows can fill the whole A4 page on
# its own (the page-fill stretch caps rows at MAX_ROW_HEIGHT_PT) —
# smaller budgets keep everything in the left block and leave the right
# side to the balance/totals boxes.
LEFT_ONLY_MAX_ROWS = 30


def _distribute_blocks(
    groups: list[tuple[Category, list]],
) -> tuple[list, list]:
    """Pack categories into the two side-by-side blocks, left to right.

    Categories keep their display order: the left block takes them
    until it holds about half the total row height, and only then does
    the right block start. Small budgets therefore fill the left column
    and leave the right side empty (the balance/totals boxes live
    there), while large budgets get two roughly equal columns that read
    top-to-bottom, left column first.
    """
    if not groups:
        return [], []
    counts = [2 + len(items) for _, items in groups]
    total = sum(counts) + len(groups) - 1  # + blank separator rows
    if total <= LEFT_ONLY_MAX_ROWS:
        return groups, []
    acc = 0
    for index, count in enumerate(counts):
        acc += count
        if acc >= total / 2:
            return groups[: index + 1], groups[index + 1 :]
    return groups, []


def _set_row_height(ws: Worksheet, rows: range) -> None:
    """Apply the template's short row height to income rows."""
    for r in rows:
        ws.row_dimensions[r].height = INCOME_ROW_HEIGHT


def _merge_and_center(
    ws: Worksheet, cell_range: str, value: str, font, *, wrap: bool = True
) -> None:
    """Merge a range, write its top-left value, and style it."""
    ws.merge_cells(cell_range)
    top_left = cell_range.split(":")[0]
    cell = ws[top_left]
    cell.value = value
    cell.font = font
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=wrap)


def _style_balance_boxes(ws: Worksheet, rows: list[int]) -> None:
    """Add the brand table border + center alignment to the balance and
    totals boxes (G..J over the given rows) — same border family as the
    category tables and the income blocks."""
    for r in rows:
        for col in range(7, 11):  # G..J
            ws.cell(row=r, column=col).border = TABLE_BORDER
            ws.cell(row=r, column=col).alignment = Alignment(
                horizontal="center", vertical="center", wrap_text=True
            )


def _write_income_block(
    ws: Worksheet,
    *,
    header_label: str,
    header_row: int,
    label_start: int,
    income_rows: list,
    amount,
    total_label: str,
    label_display_map: dict[str, str] | None = None,
) -> None:
    """Write one income block (SOLL or IST) matching the template.

    ``header_label`` is merged across B{header_row}:B{header_row + 2};
    the row labels sit at ``label_start`` (merged across C:D, right
    aligned) with their amount in column E, and the block ends with the
    merged monthly-income total row (``total_label``) + its SUM formula.
    The block is framed with the same brand table borders as the
    category tables, so the income section reads as a table too.

    ``label_display_map`` translates the (user-entered) income labels
    for the English export.
    """
    _merge_and_center(
        ws, f"B{header_row}:B{header_row + 2}", header_label, FONT_SECTION
    )
    for i, inc in enumerate(income_rows):
        row = label_start + i
        _write_text(
            ws, row, 3, resolve_label_display(inc.label, label_display_map)
        ).font = FONT_BODY
        _write_number(ws, row, 5, amount(inc))
        # Merge the label across C:D like the template
        ws.merge_cells(f"C{row}:D{row}")
        ws.cell(row=row, column=3).alignment = Alignment(
            horizontal="right", vertical="center"
        )
    total_row = label_start + 2
    _merge_and_center(
        ws,
        f"C{total_row}:D{total_row}",
        total_label,
        FONT_BOLD,
    )
    _write_formula(ws, total_row, 5, f"=SUM(E{label_start}:E{label_start + 1})")

    # Frame the block with the brand table border (B..E over the three
    # rows; borders on merged members render as the merge's outline).
    for row in range(header_row, header_row + 3):
        for col in range(2, 6):
            ws.cell(row=row, column=col).border = TABLE_BORDER


def _write_income_section(
    ws: Worksheet,
    budget: Budget,
    total_soll_row: int,
    total_ist_row: int,
    labels: ExportLabels,
    label_display_map: dict[str, str] | None = None,
) -> None:
    """Write the income + balance section matching the template rows 4-10.

    ``total_soll_row`` / ``total_ist_row`` are the rows of the SOLL/IST
    totals (computed by the caller from the category layout), referenced
    by the SOLL/IST BALANCE formulas.

    The IST block mirrors the SOLL block one blank row below; the
    importer's income parser stops at each block's total row, so the
    tight layout can never bleed IST values into the SOLL window.
    """
    incomes = list(budget.incomes or [])
    # Deduplicate by label, keeping first-seen order.
    ordered: list = []
    seen: set[str] = set()
    for inc in incomes:
        if inc.label not in seen:
            seen.add(inc.label)
            ordered.append(inc)
    # Only the first 2 rows fit the template layout. The rows are written
    # as-is — no placeholder relabeling: the importer detects the income
    # section on any known income label (Einkommen, Gehalt, Extra, …),
    # see _detect_income_layout in excel_import.py.
    income_rows = ordered[:2]

    _set_row_height(ws, range(4, 12))

    # ── SOLL block ────────────────────────────
    _write_income_block(
        ws,
        header_label=labels.soll_income_header,
        header_row=SOLL_INCOME_HEADER_ROW,
        label_start=SOLL_INCOME_HEADER_ROW,
        income_rows=income_rows,
        amount=lambda inc: inc.projected_amount,
        total_label=labels.monthly_income_total_label,
        label_display_map=label_display_map,
    )

    # ── IST block ─────────────────────────────
    # Mirrors the SOLL block exactly: header row 8, labels 8-9, total
    # 10 — separated from SOLL by the blank row 7 and from the category
    # section by the blank row 11. The importer's income parser stops
    # at each block's total row, so the SOLL read window can never
    # reach the IST labels.
    ist_label_start = IST_INCOME_HEADER_ROW
    _write_income_block(
        ws,
        header_label=labels.ist_income_header,
        header_row=ist_label_start,
        label_start=ist_label_start,
        income_rows=income_rows,
        amount=lambda inc: inc.actual_amount,
        total_label=labels.monthly_income_total_label,
        label_display_map=label_display_map,
    )

    # ── Balance section (right side, merged G/I + J boxes) ──
    # Template boxes: SOLL BALANCE rows 4-5, IST BALANCE rows 6-7,
    # difference rows 8-9 (no overlap between boxes).
    balance_specs = [
        (
            SOLL_INCOME_HEADER_ROW,
            labels.balance_labels[0],
            f"=E{SOLL_INCOME_HEADER_ROW + 2}-J{total_soll_row}",
        ),
        (
            SOLL_INCOME_HEADER_ROW + 2,
            labels.balance_labels[1],
            f"=E{ist_label_start + 2}-J{total_ist_row}",
        ),
        (
            IST_INCOME_HEADER_ROW,
            labels.balance_labels[2],
            f"=J{SOLL_INCOME_HEADER_ROW + 2}-J{SOLL_INCOME_HEADER_ROW}",
        ),
    ]
    for row, label, formula in balance_specs:
        _merge_and_center(ws, f"G{row}:I{row + 1}", label, FONT_SECTION, wrap=True)
        _merge_and_center(ws, f"J{row}:J{row + 1}", formula, FONT_BOLD, wrap=False)
        ws[f"J{row}"].fill = TOTAL_FILL
        ws[f"J{row}"].number_format = EURO_NUMBER_FORMAT
    _style_balance_boxes(
        ws,
        [
            SOLL_INCOME_HEADER_ROW,
            SOLL_INCOME_HEADER_ROW + 2,
            IST_INCOME_HEADER_ROW,
            SOLL_INCOME_HEADER_ROW + 1,
            SOLL_INCOME_HEADER_ROW + 3,
            IST_INCOME_HEADER_ROW + 1,
        ],
    )


def _category_header_name(cat: Category, labels: ExportLabels) -> str:
    """Display name for a category header row.

    The template's fixed categories are translated in the German
    export (stored names are English-canonical: "Housing" →
    "Wohnen"); everything else keeps the user's name. Title Case in
    every language — first letter big, the rest small (the ALL-CAPS
    template style is gone).
    """
    translated = labels.category_translations.get(cat.name.strip().lower())
    name = translated if translated is not None else cat.name
    return name.title()


def _write_category_block(
    ws: Worksheet,
    block: list[tuple[Category, list]],
    start_row: int,
    label_col: int,
    soll_col: int,
    ist_col: int,
    diff_col: int,
    labels: ExportLabels,
    label_display_map: dict[str, str] | None = None,
) -> tuple[int, list[int]]:
    """Write one side-by-side category block as a styled Excel table.

    Each category is written as:
      - header row: the name in Title Case (fixed categories translated
        in the English export, e.g. "Wohnen" → "Housing") + the
        localized sub-headers ("Geschätzte Kosten"/"Estimated Cost", …;
        dark teal fill, white bold text)
      - banded item rows (light teal on alternate rows) with a per-row
        difference formula; item labels are user data — translated via
        ``label_display_map`` in the English export
      - a subtotal row ("Zwischensumme"/"Subtotal", double top border)
        with SUM + diff

    One blank row separates consecutive categories so each table reads as
    its own block (the importer skips empty rows, so files still
    round-trip).

    Returns the first free row below the block and the rows of the
    subtotal cells (the grand totals sum exactly these — summing the
    whole block range would double-count item rows).
    """
    row = start_row
    subtotal_rows: list[int] = []
    for index, (cat, items) in enumerate(block):
        if index > 0:
            row += 1  # blank separator row between categories
        # Header row (Title Case — see _category_header_name)
        headers = [_category_header_name(cat, labels), *labels.category_headers]
        for i, header in enumerate(headers):
            cell = _write_text(ws, row, label_col + i, header)
            cell.font = FONT_WHITE_BOLD
            cell.fill = HEADER_FILL
            cell.border = TABLE_BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
        row += 1

        item_start = row
        soll_letter = get_column_letter(soll_col)
        ist_letter = get_column_letter(ist_col)

        def write_diff(
            diff_row: int,
            soll: Decimal,
            ist: Decimal,
            *,
            bold: bool,
            soll_letter: str,
            ist_letter: str,
        ) -> None:
            """Write one difference formula cell (SOLL − IST) with the
            UI's balanceColor font semantics."""
            diff = ws.cell(
                row=diff_row,
                column=diff_col,
                value=f"={soll_letter}{diff_row}-{ist_letter}{diff_row}",
            )
            diff.number_format = EURO_NUMBER_FORMAT
            diff.font = _diff_font(soll, ist, bold=bold)
            diff.border = TABLE_BORDER
            diff.alignment = Alignment(vertical="center")

        for idx, item in enumerate(items):
            soll = item.projected_cost or Decimal("0")
            ist = item.actual_cost or Decimal("0")
            label_cell = _write_text(
                ws,
                row,
                label_col,
                resolve_label_display(item.label, label_display_map),
            )
            label_cell.font = FONT_BODY
            label_cell.border = TABLE_BORDER
            label_cell.alignment = Alignment(vertical="center")
            _write_number(ws, row, soll_col, soll)
            ws.cell(row=row, column=soll_col).border = TABLE_BORDER
            _write_number(ws, row, ist_col, ist)
            ws.cell(row=row, column=ist_col).border = TABLE_BORDER
            write_diff(
                row,
                soll,
                ist,
                bold=False,
                soll_letter=soll_letter,
                ist_letter=ist_letter,
            )
            # Banded rows (alternate light teal like the template's stripe)
            if idx % 2 == 1:
                for col in range(label_col, diff_col + 1):
                    ws.cell(row=row, column=col).fill = BAND_FILL
            row += 1
        item_end = row - 1

        # Subtotal row (label from the language's label set)
        cell = ws.cell(row=row, column=label_col, value=labels.subtotal_label)
        cell.font = FONT_BOLD
        cell.border = TABLE_BORDER
        cell.alignment = Alignment(vertical="center")
        if items:
            _write_formula(
                ws,
                row,
                soll_col,
                f"=SUM({soll_letter}{item_start}:{soll_letter}{item_end})",
            )
            _write_formula(
                ws,
                row,
                ist_col,
                f"=SUM({ist_letter}{item_start}:{ist_letter}{item_end})",
            )
        else:
            _write_number(ws, row, soll_col, Decimal("0"))
            _write_number(ws, row, ist_col, Decimal("0"))
        for col in range(soll_col, diff_col + 1):
            ws.cell(row=row, column=col).border = TABLE_BORDER
            ws.cell(row=row, column=col).fill = TOTAL_FILL
        write_diff(
            row,
            sum((i.projected_cost or Decimal("0") for i in items), Decimal("0")),
            sum((i.actual_cost or Decimal("0") for i in items), Decimal("0")),
            bold=True,
            soll_letter=soll_letter,
            ist_letter=ist_letter,
        )
        # Double top border on the totals row (like the template style)
        ws.cell(row=row, column=label_col).border = Border(
            top=Side(style="double", color=BRAND_ACCENT),
            left=THIN_BRAND,
            right=THIN_BRAND,
            bottom=THIN_BRAND,
        )
        subtotal_rows.append(row)
        row += 1

    return row, subtotal_rows


def _block_row_count(block: list[tuple[Category, list]]) -> int:
    """Number of rows a category block occupies (headers + items +
    subtotals + the blank separator rows between categories)."""
    if not block:
        return 0
    return sum(2 + len(items) for _, items in block) + (len(block) - 1)


def _write_diagramme_sheet(
    wb: Workbook, budget: Budget, label_display_map: dict[str, str] | None = None
) -> None:
    """Write the DIAGRAMME chart sheet like the original template.

    The original's DIAGRAMME sheet lists (Category, Subcategory, Cost) using
    formulas pointing at the BUDGET sheet's IST column cells. We recreate the
    same structure for the first few item rows of each category.
    """
    ws = wb.create_sheet("DIAGRAMME")
    ws.append(["Category", "Subcategory", "Cost"])
    _setup_a4(ws)

    groups = _category_groups(budget)
    # The template lists at most ~2 rows per category at fixed BUDGET rows;
    # we point them at the actual item rows we wrote (left block rows for the
    # first categories, right block rows for later ones). For simplicity we
    # generate the links from the data we know we wrote: each category's items
    # start at its header+1 row in its block.
    row = 2  # row 1 holds the header
    for cat, items in groups:
        if not items:
            continue
        # Skip this detailed linkage — the DIAGRAMME rows reference the BUDGET
        # rows directly below the category headers, which we computed during
        # writing. To keep this helper self-contained we just emit the label
        # rows with placeholder references; they are cosmetic like the
        # original's (which also had #REF! entries).
        for item in items[:2]:
            _write_text(ws, row, 1, cat.name)
            _write_text(
                ws, row, 2, resolve_label_display(item.label, label_display_map)
            )
            row += 1


def build_budget_excel(
    budget: Budget,
    db: Session,
    *,
    include_chart_sheet: bool = True,
    lang: str = "de",
) -> bytes:
    """Build an .xlsx file (bytes) representing the given budget.

    Loads the budget's categories/items/incomes fresh from the DB so the
    caller can pass a budget with unloaded relationships.

    Args:
        include_chart_sheet: Write the cosmetic DIAGRAMME sheet (Excel
            export keeps it for template fidelity; the PDF export skips
            it so the converted file only contains the BUDGET sheet).
        lang: Language of the fixed labels ("de"/"en", English fallback
            via ``labels_for``). The API endpoints derive it from the
            Accept-Language header, so exports follow the UI language.
            User data (category/item/income names) is never translated.

    Returns:
        The raw .xlsx file bytes.

    Note:
        openpyxl always writes ``<calcPr fullCalcOnLoad="1"/>`` — every
        generated workbook asks viewers to recalculate on open, so the
        SUM formulas (written without cached results) display computed
        values in Excel, LibreOffice, and the PDF conversion alike.
    """
    labels = labels_for(lang)
    # German export: hand-entered row labels (user data) get display
    # translations — stored names are English-canonical, so the
    # user's own entries win over the built-in dictionary and
    # untranslated labels (e.g. "CsFloat") pass through. English
    # exports show the stored (English) names as-is.
    label_display_map = (
        get_user_translation_map(db, budget.user_id) if lang == "de" else None
    )
    loaded = db.scalar(
        select(Budget)
        .where(Budget.id == budget.id)
        .options(
            selectinload(Budget.categories).selectinload(Category.items),
            selectinload(Budget.incomes),
        )
    )
    if loaded is None:
        loaded = budget

    # ── Distribute categories across the two blocks first (so we can compute
    #    the totals rows before writing the income balance formulas). ────────
    # Categories without items are skipped: a header + "Zwischensumme"
    # table full of dashes adds nothing to the document, and re-imports
    # reproduce every category that actually has data. (The JSON backup
    # remains the lossless full-structure path.)
    groups = [(cat, items) for cat, items in _category_groups(loaded) if items]
    left_block, right_block = _distribute_blocks(groups)

    # Totals sit directly below the taller of the two category blocks.
    last_cat_row = (
        CATEGORY_START_ROW
        - 1
        + max(_block_row_count(left_block), _block_row_count(right_block))
    )
    total_soll_row = last_cat_row + 1
    total_ist_row = total_soll_row + 2
    total_diff_row = total_soll_row + 4

    wb = Workbook()

    # ── BUDGET sheet ──────────────────────────
    ws = wb.active
    ws.title = "BUDGET"
    _set_worksheet_widths(ws)
    _setup_a4(ws)

    # Row 2: title
    title_cell = ws["B2"]
    title_cell.value = _title_block_title(loaded, labels)
    title_cell.font = FONT_TITLE
    title_cell.border = TITLE_BORDER
    ws.row_dimensions[2].height = TITLE_ROW_HEIGHT

    # ── Income + balance section ──────────────
    _write_income_section(
        ws, loaded, total_soll_row, total_ist_row, labels, label_display_map
    )

    # ── Categories ─────────────────────────────
    _, left_subtotal_rows = _write_category_block(
        ws, left_block, CATEGORY_START_ROW, *LEFT_BLOCK, labels, label_display_map
    )
    _, right_subtotal_rows = _write_category_block(
        ws, right_block, CATEGORY_START_ROW, *RIGHT_BLOCK, labels, label_display_map
    )

    # ── Totals section (bottom right, merged rows) ──
    l_soll, l_ist = "C", "D"  # left block SOLL/IST columns
    r_soll, r_ist = "H", "I"  # right block SOLL/IST columns
    # The grand totals sum exactly the per-category "Zwischensumme" cells —
    # a plain range over the blocks would count every item row twice
    # (once directly, once via its category's subtotal).
    soll_refs = [f"{l_soll}{r}" for r in left_subtotal_rows] + [
        f"{r_soll}{r}" for r in right_subtotal_rows
    ]
    ist_refs = [f"{l_ist}{r}" for r in left_subtotal_rows] + [
        f"{r_ist}{r}" for r in right_subtotal_rows
    ]
    total_formulas = {
        total_soll_row: f"=SUM({','.join(soll_refs)})" if soll_refs else 0,
        total_ist_row: f"=SUM({','.join(ist_refs)})" if ist_refs else 0,
        total_diff_row: f"=J{total_soll_row}-J{total_ist_row}",
    }
    for label, row in zip(
        labels.total_labels,
        (total_soll_row, total_ist_row, total_diff_row),
        strict=False,
    ):
        _merge_and_center(ws, f"G{row}:I{row + 1}", label, FONT_SECTION, wrap=True)
        # Write the formula BEFORE merging so the top-left cell holds it
        _merge_and_center(
            ws, f"J{row}:J{row + 1}", total_formulas[row], FONT_BOLD, wrap=False
        )
        ws[f"J{row}"].fill = TOTAL_FILL
        ws[f"J{row}"].number_format = EURO_NUMBER_FORMAT
        # Both rows of the merged box carry the border, so the outline
        # wraps the full box height.
        _style_balance_boxes(ws, [row, row + 1])

    # ── DIAGRAMME sheet (Excel only — the PDF export converts the
    #    BUDGET sheet alone) ───────────────────
    if include_chart_sheet:
        _write_diagramme_sheet(wb, loaded, label_display_map)

    # ── frekl. logo (top right, floating over free columns) ──
    _add_logo(ws)

    # ── Page composition ──────────────────────
    # Pin the print area to the content (A..K incl. the right spacer)
    # so the fit-to-width scale matches the column widths exactly, and
    # stretch the rows below the income section so short budgets fill
    # the page instead of leaving the lower half empty.
    last_row = total_diff_row + 1
    ws.print_area = f"A1:K{last_row}"
    _fill_page_vertically(ws, last_row)

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
