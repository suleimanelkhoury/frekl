"""Seed script — populate the database with sample data for July 2026.

Usage:
    python -m app.seed

This will:
  1. Run migrations to create tables (if needed)
  2. Create a demo user (demo@budget.app / demopassword)
  3. Create a "Juli 2026" budget with all categories, income, and expense items
"""

from decimal import Decimal
from typing import TYPE_CHECKING

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password  # — created in Section 3
from app.models import Budget, Category, ExpenseItem, Income, User

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


def seed() -> None:
    """Seed the database with sample data."""
    # Create tables if they don't exist (dev convenience; use Alembic in prod)
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        # ── Check if already seeded ───────────────
        existing = db.query(User).filter_by(email="demo@budget.app").first()
        if existing:
            print("Database already seeded. Skipping.")
            return

        # ── Demo user ─────────────────────────────
        user = User(
            email="demo@budget.app",
            password_hash=hash_password("demopassword"),
        )
        db.add(user)
        db.flush()  # get user.id

        # ── Budget: Juli 2026 ─────────────────────
        budget = Budget(
            user_id=user.id,
            title="July 2026",
            month=7,
            year=2026,
        )
        db.add(budget)
        db.flush()  # get budget.id

        # ── Income ────────────────────────────────
        # Stored names are English-canonical (the German UI translates
        # them for display).
        incomes = [
            Income(
                budget_id=budget.id,
                label="Income",
                projected_amount=Decimal("2500.00"),
                actual_amount=Decimal("2500.00"),
            ),
            Income(
                budget_id=budget.id,
                label="Extra",
                projected_amount=Decimal("300.00"),
                actual_amount=Decimal("450.00"),
            ),
        ]
        db.add_all(incomes)

        # ── Categories & Expense Items ────────────
        # English-canonical names (display translations happen in the
        # German UI / German export).
        categories_data = [
            (
                "Housing",
                [
                    ("Rent", "900.00", "900.00"),
                    ("Electricity", "80.00", "75.50"),
                    ("Water", "40.00", "38.00"),
                    ("Internet", "35.00", "35.00"),
                    ("Garbage collection", "20.00", "20.00"),
                ],
            ),
            (
                "Transportation",
                [
                    ("Fuel", "150.00", "165.00"),
                    ("Car insurance", "50.00", "50.00"),
                    ("Transit ticket", "49.00", "49.00"),
                ],
            ),
            (
                "Food",
                [
                    ("Groceries", "400.00", "420.00"),
                    ("Restaurant", "100.00", "130.00"),
                    ("Coffee", "30.00", "25.00"),
                ],
            ),
            (
                "Entertainment",
                [
                    ("Streaming", "25.00", "25.00"),
                    ("Cinema", "40.00", "15.00"),
                    ("Games", "50.00", "0.00"),
                ],
            ),
            (
                "Insurance",
                [
                    ("Health insurance", "120.00", "120.00"),
                    ("Liability insurance", "10.00", "10.00"),
                ],
            ),
            (
                "Investments",
                [
                    ("ETF savings plan", "200.00", "200.00"),
                    ("Building savings", "50.00", "50.00"),
                ],
            ),
            (
                "Pets",
                [
                    ("Pet food", "60.00", "55.00"),
                    ("Vet", "30.00", "0.00"),
                ],
            ),
            (
                "Gifts",
                [
                    ("Birthday", "50.00", "35.00"),
                ],
            ),
            (
                "Personal Care",
                [
                    ("Hairdresser", "25.00", "25.00"),
                    ("Cosmetics", "20.00", "15.00"),
                ],
            ),
            (
                "Legal",
                [
                    ("Lawyer", "0.00", "0.00"),
                ],
            ),
            (
                "Bank Account",
                [
                    ("Account fee", "5.00", "5.00"),
                ],
            ),
            (
                "Taxes",
                [
                    ("Tax advisor", "50.00", "50.00"),
                ],
            ),
        ]

        for sort_order, (cat_name, items) in enumerate(categories_data):
            category = Category(
                budget_id=budget.id,
                name=cat_name,
                sort_order=sort_order,
            )
            db.add(category)
            db.flush()

            for label, projected, actual in items:
                db.add(
                    ExpenseItem(
                        category_id=category.id,
                        label=label,
                        projected_cost=Decimal(projected),
                        actual_cost=Decimal(actual),
                    )
                )

        db.commit()
        print("✓ Database seeded successfully!")
        print("  User: demo@budget.app / demopassword")
        print(f"  Budget: {budget.title} ({budget.id})")
        print(f"  Categories: {len(categories_data)}")
        print(
            f"  Income entries: {len(incomes)}, "
            f"Expense items: {sum(len(items) for _, items in categories_data)}"
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
