"""Shared service helpers — ownership checks and common queries.

All functions raise AppException subclasses (NotFoundError, ForbiddenError)
which carry both German and English messages. The global exception handler
picks the language based on the Accept-Language header.
"""

from sqlalchemy.orm import Session, noload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.budget import Budget
from app.models.category import Category
from app.models.expense_item import ExpenseItem
from app.models.income import Income
from app.models.notification import GoalNotification
from app.models.savings_goal import SavingsGoal
from app.models.user import User
from app.models.yearly_goal import YearlyGoal

# The Budget's relationships are `lazy="selectin"`, so a plain load of a
# budget row eager-loads its whole subtree (incomes, categories, items).
# The child-ownership walks below only read `user_id` off the budget —
# loading its collections there would pull every row of the month into
# memory on every child mutation. These options suppress exactly that
# (scalar columns stay loaded); get_user_budget keeps the eager load,
# because its callers (detail view, exports, clone, delete cascade) do
# walk the collections.
_BUDGET_SCALARS_ONLY = (noload(Budget.incomes), noload(Budget.categories))


def get_user_budget(db: Session, budget_id: int, user: User) -> Budget:
    """Fetch a budget by ID, ensuring it belongs to the given user.

    Raises NotFoundError (404) if the budget doesn't exist.
    Raises ForbiddenError (403) if it belongs to another user.
    """
    budget = db.get(Budget, budget_id)
    if budget is None:
        raise NotFoundError("Budget", budget_id)
    if budget.user_id != user.id:
        raise ForbiddenError("Budget")
    return budget


def get_user_category(db: Session, category_id: int, user: User) -> Category:
    """Fetch a category by ID, ensuring its budget belongs to the given user."""
    category = db.get(Category, category_id)
    if category is None:
        raise NotFoundError("Category", category_id)
    # Walk up to the budget to check ownership (collections unloaded —
    # see _BUDGET_SCALARS_ONLY above; the category's own items stay
    # loaded, the delete cascade needs them).
    budget = db.get(Budget, category.budget_id, options=_BUDGET_SCALARS_ONLY)
    if budget is None or budget.user_id != user.id:
        raise ForbiddenError("Category")
    return category


def get_user_income(db: Session, income_id: int, user: User) -> Income:
    """Fetch an income entry by ID, ensuring its budget belongs to the given user."""
    income = db.get(Income, income_id)
    if income is None:
        raise NotFoundError("Income", income_id)
    budget = db.get(Budget, income.budget_id, options=_BUDGET_SCALARS_ONLY)
    if budget is None or budget.user_id != user.id:
        raise ForbiddenError("Income")
    return income


def get_user_expense_item(db: Session, item_id: int, user: User) -> ExpenseItem:
    """Fetch an expense item by ID, ensuring its budget belongs to the given user."""
    item = db.get(ExpenseItem, item_id)
    if item is None:
        raise NotFoundError("Expense item", item_id)
    category = db.get(Category, item.category_id)
    if category is None:
        raise NotFoundError("Expense item", item_id)
    budget = db.get(Budget, category.budget_id, options=_BUDGET_SCALARS_ONLY)
    if budget is None or budget.user_id != user.id:
        raise ForbiddenError("Expense item")
    return item


def get_user_goal(db: Session, goal_id: int, user: User) -> SavingsGoal:
    """Fetch a savings goal by ID, ensuring it belongs to the given user."""
    goal = db.get(SavingsGoal, goal_id)
    if goal is None:
        raise NotFoundError("Savings goal", goal_id)
    if goal.user_id != user.id:
        raise ForbiddenError("Savings goal")
    return goal


def get_user_yearly_goal(db: Session, goal_id: int, user: User) -> YearlyGoal:
    """Fetch a yearly goal by ID, ensuring it belongs to the given user."""
    goal = db.get(YearlyGoal, goal_id)
    if goal is None:
        raise NotFoundError("Yearly goal", goal_id)
    if goal.user_id != user.id:
        raise ForbiddenError("Yearly goal")
    return goal


def get_user_notification(
    db: Session, notification_id: int, user: User
) -> GoalNotification:
    """Fetch a notification by ID, ensuring it belongs to the given user."""
    row = db.get(GoalNotification, notification_id)
    if row is None:
        raise NotFoundError("Notification", notification_id)
    if row.user_id != user.id:
        raise ForbiddenError("Notification")
    return row
