"""Budgets router — CRUD endpoints for monthly budgets."""

from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, noload

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exception_handlers import get_language
from app.models.budget import Budget
from app.models.user import User
from app.schemas.budget import (
    BudgetClone,
    BudgetCreate,
    BudgetDetail,
    BudgetResponse,
    BudgetUpdate,
    PrefillStrategy,
)
from app.schemas.investments import InvestmentsResponse
from app.schemas.summary import (
    BudgetAnalysisResponse,
    BudgetComparison,
    CategoryTrendResponse,
    ChartDataPoint,
    ItemHistoryEntry,
    ItemHistoryResponse,
    RecurringResponse,
    TopItem,
    TopItemsResponse,
    YearlyComparison,
)
from app.services.analysis import analyze_user_labels
from app.services.budget_content import assert_month_available
from app.services.budget_naming import display_name
from app.services.chronology import chronological_budgets
from app.services.clone import clone_budget as clone_budget_from_source
from app.services.crud import apply_update
from app.services.excel_export import build_budget_excel
from app.services.investments import investment_overview
from app.services.labels import simple_label
from app.services.ownership import get_user_budget
from app.services.pdf_export import build_budget_pdf
from app.services.prefill import create_prefilled_budget
from app.services.recurring import recurring_user_items
from app.services.summary import compare_user_budgets, compare_user_by_year
from app.services.touch import touch_budget

router = APIRouter(prefix="/api/budgets", tags=["budgets"])


@router.get("/", response_model=list[BudgetResponse], summary="List all budgets")
def list_budgets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Budget]:
    """List all budgets belonging to the logged-in user, sorted by date.

    The response is flat (no nested data), so the `selectin`
    relationships are suppressed here: without that, this endpoint —
    the dashboard's first request — would eager-load every income,
    category, and expense item of every budget just to render the
    cards (3,600 rows for 24 budgets instead of 24).
    """
    stmt = (
        select(Budget)
        .options(noload(Budget.incomes), noload(Budget.categories))
        .where(Budget.user_id == current_user.id)
        .order_by(Budget.year.asc(), Budget.month.asc(), Budget.id.asc())
    )
    return list(db.scalars(stmt))


@router.get(
    "/compare",
    response_model=BudgetComparison,
    summary="Compare all budgets across months",
)
def compare_budgets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BudgetComparison:
    """Return totals for every budget belonging to the logged-in user.

    Used by the multi-month comparison view to plot income, expenses, and
    balance trends over time. Budgets are sorted chronologically.
    """
    return compare_user_budgets(current_user)


@router.get(
    "/compare-yearly",
    response_model=YearlyComparison,
    summary="Compare all budgets aggregated by year",
)
def compare_budgets_yearly(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> YearlyComparison:
    """Return yearly aggregates for every budget belonging to the user.

    Aggregates income (Gehalt/Extra), expenses, balance, the amount invested,
    and per-category actual spending for each calendar year.
    """
    return compare_user_by_year(current_user)


@router.get(
    "/category-trend",
    response_model=CategoryTrendResponse,
    summary="Monthly SOLL/IST totals for one category across recent months",
)
def category_trend(
    category: str,
    months: int = Query(default=12, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CategoryTrendResponse:
    """Return the recent 6-12 month history of a single category.

    For each of the user's most recent `months` budgets, sums the
    projected and actual costs of the matching category (case-insensitive
    name match). Budgets without that category contribute zeros, so the
    trend shows gaps instead of skipping months.
    """
    needle = simple_label(category)
    budget_list = chronological_budgets(current_user.budgets)[-months:]

    trend: list[ChartDataPoint] = []
    # Category names repeat in every monthly budget — normalize each
    # distinct name once instead of once per budget.
    name_keys: dict[str, str] = {}
    for budget in budget_list:
        projected = Decimal("0")
        actual = Decimal("0")
        for cat in budget.categories:
            key = name_keys.get(cat.name)
            if key is None:
                key = simple_label(cat.name)
                name_keys[cat.name] = key
            if key != needle:
                continue
            projected = sum((item.projected_cost for item in cat.items), Decimal("0"))
            actual = sum((item.actual_cost for item in cat.items), Decimal("0"))
            break
        trend.append(
            ChartDataPoint(
                projected=projected,
                actual=actual,
                month=budget.month,
                year=budget.year,
            )
        )

    return CategoryTrendResponse(category_name=category, months=trend)


@router.get(
    "/top-items",
    response_model=TopItemsResponse,
    summary="Expense rows ranked by summed actual spending across all budgets",
)
def top_items(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TopItemsResponse:
    """Rank expense rows by their summed actual cost across ALL budgets.

    Rows with the same label (e.g. "Lidl" recurring every month) are
    aggregated, so the ranking shows which row the user spends the most
    on overall. Rows with zero total spending are excluded. Labels are
    matched case-insensitively; the first-seen spelling and category are
    returned for display.
    """
    # key (lowercased label) -> (total, category, display label)
    totals: dict[str, tuple[Decimal, str, str]] = {}
    budgets = chronological_budgets(current_user.budgets)
    for budget in budgets:
        for category in budget.categories:
            for item in category.items:
                key = simple_label(item.label)
                if key in totals:
                    total, cat, label = totals[key]
                    totals[key] = (total + item.actual_cost, cat, label)
                else:
                    totals[key] = (item.actual_cost, category.name, item.label)

    ranked = sorted(
        (entry for entry in totals.values() if entry[0] > 0),
        key=lambda entry: entry[0],
        reverse=True,
    )[:limit]

    return TopItemsResponse(
        items=[
            TopItem(label=label, category=category, total=total)
            for total, category, label in ranked
        ]
    )


@router.get(
    "/item-history",
    response_model=ItemHistoryResponse,
    summary="All expense item entries for one row label across all budgets",
)
def item_history(
    label: str = Query(min_length=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ItemHistoryResponse:
    """List every expense item matching `label` across ALL budgets.

    The companion endpoint to `/top-items`: clicking a bar in the
    top-expenses chart drills into the row's full history. Labels are
    matched case-insensitively (same aggregation rule as top-items);
    entries are returned in chronological budget order with per-entry
    SOLL/IST/difference and the summed totals.
    """
    needle = simple_label(label)
    entries: list[ItemHistoryEntry] = []
    total_projected = Decimal("0")
    total_actual = Decimal("0")

    budgets = chronological_budgets(current_user.budgets)
    for budget in budgets:
        for category in budget.categories:
            for item in category.items:
                if simple_label(item.label) != needle:
                    continue
                entries.append(
                    ItemHistoryEntry(
                        budget_id=budget.id,
                        month=budget.month,
                        year=budget.year,
                        category=category.name,
                        label=item.label,
                        projected_cost=item.projected_cost,
                        actual_cost=item.actual_cost,
                        difference=item.actual_cost - item.projected_cost,
                    )
                )
                total_projected += item.projected_cost
                total_actual += item.actual_cost

    return ItemHistoryResponse(
        label=label,
        entries=entries,
        total_projected=total_projected,
        total_actual=total_actual,
    )


@router.get(
    "/analysis",
    response_model=BudgetAnalysisResponse,
    summary="One-time rows and rows with very similar names across all budgets",
)
def analysis(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BudgetAnalysisResponse:
    """Analyze expense row labels across ALL of the user's budgets.

    Returns two lists: rows that occurred exactly once ever, and
    clusters of rows whose names are near-duplicates (likely the same
    recurring row spelled differently). Intended for cleaning up the
    row vocabulary — surfaced behind the Settings page's analysis
    button.
    """
    return analyze_user_labels(current_user)


@router.get(
    "/recurring",
    response_model=RecurringResponse,
    summary="Recurring expense rows aggregated across all budgets",
)
def recurring_items(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RecurringResponse:
    """Aggregate every recurring expense row across ALL budgets.

    Rows are grouped case-insensitively and count as recurring only
    when they appear at a regular interval (monthly, quarterly, …);
    random appearances don't qualify. Each row carries its average
    actual cost, detected cadence, first/last appearance, and a price
    trend (earliest entries vs. latest entries) that reveals
    subscriptions quietly getting more expensive. Sorted by total
    actual spending.
    """
    return recurring_user_items(current_user)


@router.get(
    "/investments",
    response_model=InvestmentsResponse,
    summary="Investing history: per-month SOLL/IST and per-row breakdown",
)
def investments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> InvestmentsResponse:
    """Aggregate the Investitionen categories across ALL budgets.

    Returns one entry per budget (chronological) with its projected and
    actual invested amounts and the running cumulative total — the
    growth of the portfolio — plus a per-row breakdown (each investment
    label's total, case-insensitively merged, most recent spelling).
    Budgets without an investment category contribute zeros.
    """
    return investment_overview(current_user)


@router.post(
    "/",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new budget",
)
def create_budget(
    budget_in: BudgetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Budget:
    """Create a new monthly budget for the logged-in user.

    With `prefill` set, the budget's SOLL rows are drafted from the
    user's history (previous budget's plan or an average of recent
    actual spending) instead of starting blank.

    A user has at most one budget per month — a duplicate month/year
    is rejected with 409 Conflict.
    """
    assert_month_available(
        db,
        user_id=current_user.id,
        month=budget_in.month,
        year=budget_in.year,
    )
    if budget_in.prefill == PrefillStrategy.NONE:
        budget = Budget(
            user_id=current_user.id,
            month=budget_in.month,
            year=budget_in.year,
        )
        db.add(budget)
        db.commit()
        db.refresh(budget)
        return budget
    return create_prefilled_budget(current_user, budget_in, db)


def _export_filename(budget: Budget, extension: str, lang: str) -> str:
    """Download filename for a budget export ("budget-<month year>.<ext>").

    The name is the budget's derived display name (there is no stored
    title), in the export's language: "budget-Dezember 2026.xlsx" or
    "budget-December 2026.pdf" — see services/budget_naming.
    """
    safe_name = (
        display_name(budget.month, budget.year, lang)
        .replace("/", "-")
        .replace("\\", "-")
    )
    return f"budget-{safe_name}.{extension}"


@router.get(
    "/{budget_id}/export",
    summary="Export a budget to an Excel file",
    responses={
        200: {
            "description": "The budget as an .xlsx file in the import template format",
            "content": {
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {},
            },
        }
    },
)
def export_budget(
    budget_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Export a budget to an .xlsx file that can be re-imported.

    The generated workbook uses the same layout as the personal monthly
    budget template understood by ``POST /api/budgets/import`` — income
    SOLL/IST blocks, two side-by-side category blocks, and per-category
    subtotal rows — so the exported file round-trips through the import
    endpoint. The fixed labels follow the UI language (Accept-Language
    header, English fallback); user data is never translated.
    """
    budget = get_user_budget(db, budget_id, current_user)
    lang = get_language(request)
    xlsx_bytes = build_budget_excel(budget, db, lang=lang)

    return Response(
        content=xlsx_bytes,
        media_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": (
                f'attachment; filename="{_export_filename(budget, "xlsx", lang)}"'
            ),
        },
    )


@router.get(
    "/{budget_id}/export/pdf",
    summary="Export a budget as a PDF file",
    responses={
        200: {
            "description": "The budget as a PDF mirroring the Excel export",
            "content": {"application/pdf": {}},
        }
    },
)
def export_budget_pdf(
    budget_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Export a budget as a PDF that looks like the Excel export.

    The same styled workbook (layout, fonts, colors, A4 print setup) is
    generated and converted with LibreOffice, so the PDF always matches
    what printing the Excel export would produce — in the same language
    (Accept-Language header, English fallback).
    """
    budget = get_user_budget(db, budget_id, current_user)
    lang = get_language(request)
    pdf_bytes = build_budget_pdf(budget, db, lang=lang)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{_export_filename(budget, "pdf", lang)}"'
            ),
        },
    )


@router.get(
    "/{budget_id}",
    response_model=BudgetDetail,
    summary="Get a budget with all details",
)
def get_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Budget:
    """Get a single budget with all its categories, items, and income."""
    return get_user_budget(db, budget_id, current_user)


@router.put(
    "/{budget_id}",
    response_model=BudgetResponse,
    summary="Update a budget",
)
def update_budget(
    budget_id: int,
    budget_in: BudgetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Budget:
    """Update a budget's month or year.

    Moving a budget onto a month/year that already has another budget
    is rejected with 409 Conflict.
    """
    budget = get_user_budget(db, budget_id, current_user)

    assert_month_available(
        db,
        user_id=current_user.id,
        month=budget_in.month if budget_in.month is not None else budget.month,
        year=budget_in.year if budget_in.year is not None else budget.year,
        exclude_budget_id=budget.id,
    )

    apply_update(budget, budget_in)

    # Explicit touch: the column's onupdate only fires when at least one
    # field actually changes, and the response should always carry a
    # fresh stamp after a successful edit.
    touch_budget(budget)
    db.commit()
    db.refresh(budget)
    return budget


@router.delete(
    "/{budget_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a budget",
)
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a budget and all related categories, items, and income."""
    budget = get_user_budget(db, budget_id, current_user)
    db.delete(budget)
    db.commit()


@router.post(
    "/{budget_id}/clone",
    response_model=BudgetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Clone a budget for a new month (recurring template)",
)
def clone_budget(
    budget_id: int,
    clone_in: BudgetClone,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Budget:
    """Create a new budget from an existing one.

    This powers the "recurring expense templates" feature: the source
    budget's categories, items, and income are copied so the user doesn't
    have to re-enter recurring expenses each month. By default actual
    amounts are zeroed out; pass `copy_actuals=true` to duplicate them too.
    """
    source = get_user_budget(db, budget_id, current_user)
    return clone_budget_from_source(
        source,
        month=clone_in.month,
        year=clone_in.year,
        copy_actuals=clone_in.copy_actuals,
        db=db,
    )
