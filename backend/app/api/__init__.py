"""API package — FastAPI routers."""

from app.api.auth import router as auth_router
from app.api.backup import router as backup_router
from app.api.budgets import router as budgets_router
from app.api.categories import router as categories_router
from app.api.excel_import import router as excel_import_router
from app.api.expense_items import router as expense_items_router
from app.api.goals import router as goals_router
from app.api.income import router as income_router
from app.api.label_translations import router as label_translations_router
from app.api.notifications import router as notifications_router
from app.api.search import router as search_router
from app.api.settings import router as settings_router
from app.api.summary import router as summary_router

__all__ = [
    "auth_router",
    "backup_router",
    "budgets_router",
    "categories_router",
    "excel_import_router",
    "expense_items_router",
    "goals_router",
    "income_router",
    "label_translations_router",
    "search_router",
    "notifications_router",
    "settings_router",
    "summary_router",
]
