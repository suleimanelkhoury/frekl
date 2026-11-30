"""Global search — find budgets, categories, and expense items by name.

A single endpoint powering the header search box: one substring query,
three result groups (budgets, category names, item labels).

Results are GLOBAL, not per budget: each group contains one hit per
distinct name (matched case-insensitively, like top-items / recurring),
with the number of occurrences and the most recent occurrence as
context (budget id for deep-linking, month/year for display). A
monthly row like "Streaming" therefore yields ONE hit covering all 21
budgets, not 21 separate ones.

Budgets carry no stored title — their searchable text is derived from
month/year: the month name in both UI languages plus the year ("dezember
2026 december 2026"), so "dez", "Dezember", "December", and "2026" all
find the December budget.

Matching is case-insensitive; groups are returned newest-first (ordered
by their most recent occurrence) and capped so a short needle like "a"
can't flood the response.
"""

from app.models.user import User
from app.services.chronology import chronological_budgets
from app.services.excel_layout import labels_for
from app.services.labels import simple_label
from app.schemas.search import SearchHit, SearchResponse

MAX_BUDGET_HITS = 10
MAX_CATEGORY_HITS = 10
MAX_ITEM_HITS = 20

# Month names in both UI languages — the searchable text of a budget
# ("Dezember 2026" / "December 2026" both find the same month).
_GERMAN_MONTHS = labels_for("de").month_names
_ENGLISH_MONTHS = labels_for("en").month_names


def budget_match_text(month: int, year: int) -> str:
    """Lowercased searchable text for one budget: derived, not stored.

    Both languages' month names plus the year — "dezember 2026 december
    2026" — so a needle in either language (or just the year) matches.
    """
    return (
        f"{_GERMAN_MONTHS[month - 1]} {year} "
        f"{_ENGLISH_MONTHS[month - 1]} {year}"
    ).lower()


def search_user_data(user: User, query: str) -> SearchResponse:
    """Search ALL of the user's budgets for the given substring.

    Returns aggregated hits: one per distinct budget month, category
    name, and item label.
    """
    needle = simple_label(query)
    if not needle:
        return SearchResponse(query=query, budgets=[], categories=[], items=[])

    # Normalized name -> accumulator. Iterating newest-first and using
    # setdefault means the FIRST (most recent) occurrence provides the
    # display spelling and deep-link context.
    budget_acc: dict[str, dict] = {}
    category_acc: dict[str, dict] = {}
    item_acc: dict[str, dict] = {}

    budgets = chronological_budgets(user.budgets, reverse=True)
    # Category names repeat in every monthly budget — normalize each
    # distinct name once instead of once per budget.
    cat_keys: dict[str, str] = {}
    for budget in budgets:
        key = budget_match_text(budget.month, budget.year)
        budget_acc.setdefault(
            key,
            {
                "budgets": set(),
                "budget_id": budget.id,
                "month": budget.month,
                "year": budget.year,
            },
        )["budgets"].add(budget.id)

        for category in budget.categories:
            cat_key = cat_keys.get(category.name)
            if cat_key is None:
                cat_key = simple_label(category.name)
                cat_keys[category.name] = cat_key
            cat_entry = category_acc.setdefault(
                cat_key,
                {
                    "label": category.name,
                    "budgets": set(),
                    "budget_id": budget.id,
                    "month": budget.month,
                    "year": budget.year,
                },
            )
            cat_entry["budgets"].add(budget.id)

            for item in category.items:
                if needle not in item.label.lower():
                    continue
                item_key = simple_label(item.label)
                item_acc.setdefault(
                    item_key,
                    {
                        "label": item.label,
                        "category": category.name,
                        "budgets": set(),
                        "budget_id": budget.id,
                        "month": budget.month,
                        "year": budget.year,
                    },
                )
                item_acc[item_key]["budgets"].add(budget.id)

    def to_hit(entry: dict, *, with_category: bool = False) -> SearchHit:
        return SearchHit(
            budget_id=entry["budget_id"],
            month=entry["month"],
            year=entry["year"],
            label=entry.get("label"),
            category=entry.get("category") if with_category else None,
            occurrences=len(entry["budgets"]),
        )

    return SearchResponse(
        query=query,
        budgets=[
            to_hit(e)
            for e in budget_acc.values()
            if needle in budget_match_text(e["month"], e["year"])
        ][:MAX_BUDGET_HITS],
        categories=[
            to_hit(e)
            for e in category_acc.values()
            if needle in e["label"].lower()
        ][:MAX_CATEGORY_HITS],
        items=[
            to_hit(e, with_category=True)
            for e in item_acc.values()
        ][:MAX_ITEM_HITS],
    )
