"""Row-label translations — built-in dictionary + per-user overrides.

Hand-entered labels ("Rent", "CsFloat") are user data and are stored
exactly as typed — English-canonical. This module supplies optional
*display* translations for the German UI and the German export:

- ``BUILTIN_LABEL_TRANSLATIONS``: common English finance words that
  translate without any setup.
- The ``label_translations`` table: the user's own entries and
  overrides — a user row always wins over the built-in dictionary.

Matching is normalization-based (:func:`normalize_label` — lowercase +
collapsed whitespace), so "CSFloat" and "CsFloat" are the same label.
Labels without any translation are displayed exactly as stored.

The frontend mirrors ``BUILTIN_LABEL_TRANSLATIONS`` in
``utils/labelDisplay.ts`` — keep the two in sync.
"""

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
)
from app.models.label_translation import LabelTranslation
from app.models.user import User
from app.services.labels import normalize_label

# Common English row labels and their German display names. Keys are
# normalized (lowercase, collapsed whitespace).
BUILTIN_LABEL_TRANSLATIONS: dict[str, str] = {
    # Housing / utilities
    "rent": "Miete",
    "electricity": "Strom",
    "water": "Wasser",
    "gas": "Gas",
    "heating": "Heizung",
    "rental deposit": "Mietkaution",
    "home contents": "Hausrat",
    # Communication
    "mobile phone": "Handy",
    # Transport
    "fuel": "Benzin",
    "germany ticket": "Deutschland Ticket",
    # Food
    "groceries": "Lebensmittel",
    "weekly shopping": "Wocheneinkauf",
    "bakery": "Bäckerei",
    "eating out": "Essen gehen",
    # Everyday life
    "cinema": "Kino",
    "doctor": "Arzt",
    "pharmacy": "Apotheke",
    "medication": "Medikamente",
    "hairdresser": "Friseur",
    "clothes": "Kleidung",
    "shoes": "Schuhe",
    "subscription": "Abo",
    "vacation": "Urlaub",
    # Money
    "gift": "Geschenk",
    "gifts": "Geschenke",
    "insurance": "Versicherung",
    "taxes": "Steuern",
    "savings": "Sparen",
    # Income
    "income": "Einkommen",
    "salary": "Gehalt",
    "side income": "Nebeneinkunft",
    "additional income": "Zusatzeinkommen",
    "net income": "Nettoeinkommen",
}


def resolve_label_display(
    label: str,
    user_translations: dict[str, str] | None = None,
) -> str:
    """German display name for a row label.

    ``user_translations=None`` skips translation entirely (the English
    export shows labels exactly as stored). A mapping enables it: the
    user's own entry wins over the built-in dictionary, and labels
    without any translation pass through exactly as stored (so
    untranslatable names like "CsFloat" are untouched).
    """
    if user_translations is None:
        return label
    key = normalize_label(label)
    hit = user_translations.get(key)
    if hit:
        return hit
    return BUILTIN_LABEL_TRANSLATIONS.get(key, label)


def get_user_translation_map(db: Session, user_id: int) -> dict[str, str]:
    """The user's label translations, keyed by normalized label."""
    rows = db.scalars(
        select(LabelTranslation).where(LabelTranslation.user_id == user_id)
    ).all()
    return {normalize_label(row.label): row.translation for row in rows}


def list_translations(db: Session, user: User) -> list[LabelTranslation]:
    """All of the user's translations, newest first."""
    return list(
        db.scalars(
            select(LabelTranslation)
            .where(LabelTranslation.user_id == user.id)
            .order_by(LabelTranslation.id.desc())
        )
    )


def get_user_translation(
    db: Session, translation_id: int, user: User
) -> LabelTranslation:
    """Fetch one of the user's translations by id (404 otherwise)."""
    row = db.get(LabelTranslation, translation_id)
    if row is None or row.user_id != user.id:
        raise NotFoundError("Label translation", translation_id)
    return row


def upsert_translation(
    db: Session, user: User, label: str, translation: str
) -> LabelTranslation:
    """Create a translation, or update the existing one for the same
    label (normalized match — "Miete" and "miete " are the same row)."""
    normalized = normalize_label(label)
    existing = db.scalars(
        select(LabelTranslation).where(
            LabelTranslation.user_id == user.id,
            LabelTranslation.label == normalized,
        )
    ).first()
    if existing is not None:
        existing.translation = translation.strip()
        db.commit()
        db.refresh(existing)
        return existing
    row = LabelTranslation(
        user_id=user.id,
        label=normalized,
        translation=translation.strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def update_translation(
    db: Session, user: User, translation_id: int, translation: str
) -> LabelTranslation:
    """Change the display name of one of the user's translations."""
    row = get_user_translation(db, translation_id, user)
    row.translation = translation.strip()
    db.commit()
    db.refresh(row)
    return row


def delete_translation(db: Session, user: User, translation_id: int) -> None:
    """Remove one of the user's translations (falls back to the
    built-in dictionary or the raw label)."""
    row = get_user_translation(db, translation_id, user)
    db.delete(row)
    db.commit()


def rename_label(
    db: Session, user: User, label: str, new_label: str
) -> dict[str, int]:
    """Rename a stored row label everywhere it appears.

    The Settings translations page lists one row per distinct label;
    editing the stored (English) name there renames every occurrence
    across all of the user's budgets — expense items and income rows —
    so label history and cross-budget aggregations stay continuous.

    Matching is normalization-based: every stored variant ("Rent",
    "rent") of the same label is renamed to ``new_label`` exactly as
    typed. Renaming to a name that is already a *different* label of
    the same user is rejected (409) — merging two rows is a manual
    decision, never a side effect of a rename. Case-only corrections
    ("rent" → "Rent") are allowed.

    The user's display-translation row (if any) follows the label to
    its new name; identity rows and rows whose target already has an
    entry are dropped.

    Returns {"items": n, "incomes": m}.
    """
    from app.models.budget import Budget
    from app.models.category import Category
    from app.models.expense_item import ExpenseItem
    from app.models.income import Income
    from app.services.touch import touch_budgets_by_ids

    old_key = normalize_label(label)
    new_name = new_label.strip()
    new_key = normalize_label(new_name)
    if not new_key:
        raise BadRequestError(
            "The new label must not be empty.",
            "Der neue Begriff darf nicht leer sein.",
        )

    item_variants = set(
        db.scalars(
            select(ExpenseItem.label)
            .join(Category, Category.id == ExpenseItem.category_id)
            .join(Budget, Budget.id == Category.budget_id)
            .where(Budget.user_id == user.id)
            .distinct()
        )
    )
    income_variants = set(
        db.scalars(
            select(Income.label)
            .join(Budget, Budget.id == Income.budget_id)
            .where(Budget.user_id == user.id)
            .distinct()
        )
    )
    all_variants = item_variants | income_variants
    # Each variant's normalized key, computed once (the checks below
    # would otherwise re-normalize the same strings several times).
    variant_keys = {variant: normalize_label(variant) for variant in all_variants}

    old_variants = {
        variant for variant, key in variant_keys.items() if key == old_key
    }
    if not old_variants:
        raise NotFoundError("Label")

    if new_key != old_key:
        clash = any(
            key == new_key for key in variant_keys.values() if key != old_key
        )
        if clash:
            raise ConflictError(
                f'The label "{new_name}" is already in use. Rename the '
                f"other row first or delete it.",
                f'Der Begriff „{new_name}" wird bereits verwendet. '
                f"Benenne zuerst die andere Zeile um oder lösche sie.",
            )

    # ── Rename every stored occurrence ────────────────────
    item_rows = db.execute(
        select(ExpenseItem.id, Category.budget_id)
        .join(Category, Category.id == ExpenseItem.category_id)
        .join(Budget, Budget.id == Category.budget_id)
        .where(Budget.user_id == user.id, ExpenseItem.label.in_(old_variants))
    ).all()
    income_rows = db.execute(
        select(Income.id, Income.budget_id)
        .join(Budget, Budget.id == Income.budget_id)
        .where(Budget.user_id == user.id, Income.label.in_(old_variants))
    ).all()

    counts = {"items": 0, "incomes": 0}
    if item_rows:
        db.execute(
            update(ExpenseItem)
            .where(ExpenseItem.id.in_([row[0] for row in item_rows]))
            .values(label=new_name)
            .execution_options(synchronize_session=False)
        )
        counts["items"] = len(item_rows)
    if income_rows:
        db.execute(
            update(Income)
            .where(Income.id.in_([row[0] for row in income_rows]))
            .values(label=new_name)
            .execution_options(synchronize_session=False)
        )
        counts["incomes"] = len(income_rows)

    touched_budget_ids = {row[1] for row in item_rows}
    touched_budget_ids.update(row[1] for row in income_rows)
    touch_budgets_by_ids(db, touched_budget_ids)

    # ── The display-translation row follows the label ─────
    if new_key != old_key:
        row = db.scalars(
            select(LabelTranslation).where(
                LabelTranslation.user_id == user.id,
                LabelTranslation.label == old_key,
            )
        ).first()
        if row is not None:
            if normalize_label(row.translation) == new_key:
                # The translation became the identity — the built-in
                # dictionary covers it.
                db.delete(row)
            elif (
                db.scalars(
                    select(LabelTranslation).where(
                        LabelTranslation.user_id == user.id,
                        LabelTranslation.label == new_key,
                    )
                ).first()
                is not None
            ):
                # An entry for the new label already exists — it wins.
                db.delete(row)
            else:
                row.label = new_key

    db.commit()
    return counts


def used_labels(db: Session, user: User) -> list[dict]:
    """Every distinct row label the user has ever entered, with usage
    counts and the current German display name.

    Built for the Settings translations page: one row per label across
    all budgets, most-used first. ``translation``/``source`` report the
    effective display name — the user's own entry ("user"), the
    built-in dictionary ("builtin"), or none (``None`` — untranslated).
    """
    from sqlalchemy import func, literal, union_all

    from app.models.budget import Budget
    from app.models.category import Category
    from app.models.expense_item import ExpenseItem
    from app.models.income import Income

    item_counts = (
        select(
            ExpenseItem.label.label("label"),
            func.count().label("occurrences"),
            literal("item").label("kind"),
        )
        .select_from(ExpenseItem)
        .join(Category, Category.id == ExpenseItem.category_id)
        .join(Budget, Budget.id == Category.budget_id)
        .where(Budget.user_id == user.id)
        .group_by(ExpenseItem.label)
    )
    income_counts = (
        select(
            Income.label.label("label"),
            func.count().label("occurrences"),
            literal("income").label("kind"),
        )
        .select_from(Income)
        .join(Budget, Budget.id == Income.budget_id)
        .where(Budget.user_id == user.id)
        .group_by(Income.label)
    )
    merged: dict[str, dict] = {}
    for label, occurrences, kind in db.execute(
        union_all(item_counts, income_counts)
    ):
        entry = merged.setdefault(normalize_label(label), {
            "label": label,
            "occurrences": 0,
            "kinds": set(),
        })
        entry["occurrences"] += occurrences
        entry["kinds"].add(kind)

    user_map = get_user_translation_map(db, user.id)
    rows = []
    for entry in merged.values():
        key = normalize_label(entry["label"])
        if key in user_map:
            translation, source = user_map[key], "user"
        elif key in BUILTIN_LABEL_TRANSLATIONS:
            translation, source = (
                BUILTIN_LABEL_TRANSLATIONS[key],
                "builtin",
            )
        else:
            translation, source = None, None
        rows.append(
            {
                "label": entry["label"],
                "occurrences": entry["occurrences"],
                "kinds": sorted(entry["kinds"]),
                "translation": translation,
                "source": source,
            }
        )
    rows.sort(key=lambda r: (-r["occurrences"], r["label"].lower()))
    return rows
