"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    auth_router,
    backup_router,
    budgets_router,
    categories_router,
    excel_import_router,
    expense_items_router,
    goals_router,
    income_router,
    label_translations_router,
    notifications_router,
    search_router,
    settings_router,
    summary_router,
)
from app.core.config import settings, validate_security_settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.core.rate_limit import RATE_LIMIT_RULES, RateLimitMiddleware

# Initialize structured logging
setup_logging(debug=settings.DEBUG)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Validate security-critical settings before serving requests."""
    validate_security_settings()
    logger.info(
        "app_starting", app_name=settings.APP_NAME, version=settings.APP_VERSION
    )
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
    # Interactive API docs are a dev tool — don't advertise the API
    # surface on a production deployment.
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url=(f"{settings.API_V1_PREFIX}/openapi.json" if settings.DEBUG else None),
)

# Register global exception handlers
register_exception_handlers(app)

# CORS — allow the frontend dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # Content-Disposition carries the export's download filename
    # (budget-<month year>.xlsx/pdf); without exposing it the browser
    # hides the header from the frontend and downloads fall back to
    # "budget-<id>".
    expose_headers=["Content-Disposition"],
)

# Rate limiting — brute-force protection for login/register
# (see app/core/rate_limit.py)
app.add_middleware(RateLimitMiddleware, rules=RATE_LIMIT_RULES)

logger.info("app_initialized", app_name=settings.APP_NAME, version=settings.APP_VERSION)

# ── Routers ──────────────────────────────────
app.include_router(auth_router)
app.include_router(backup_router)
app.include_router(budgets_router)
app.include_router(income_router)
app.include_router(categories_router)
app.include_router(expense_items_router)
app.include_router(goals_router)
app.include_router(label_translations_router)
app.include_router(summary_router)
app.include_router(search_router)
app.include_router(notifications_router)
app.include_router(settings_router)
app.include_router(excel_import_router)


@app.get("/api/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "version": settings.APP_VERSION}


@app.get("/", tags=["root"])
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {"message": "frekl API — see /docs for documentation"}
