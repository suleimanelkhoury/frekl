"""Pytest configuration and shared fixtures."""

import os
import shutil

# Disable rate limiting for the general test suite — the fixtures below
# register users constantly and would trip the limiter nondeterministically.
# The limiter itself is tested explicitly in test_rate_limit.py.
os.environ["RATE_LIMIT_ENABLED"] = "false"

# The suite runs the app in debug mode: the docs routes are served and
# the startup security guard is skipped (the default SECRET_KEY is fine
# in tests — see test_docs_visibility). Set explicitly instead of
# relying on a .env file next to the working directory, so the suite
# behaves identically no matter where pytest is started from.
os.environ["DEBUG"] = "true"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app

# ── LibreOffice-dependent tests ───────────────────────────────
# Two conversion paths exist: a soffice binary on PATH, or the converter
# sidecar (converter/) reached through PDF_CONVERTER_URL.
#
# requires_soffice     — the test drives soffice itself (the Excel formula
#                        check); a converter does not help it.
# requires_pdf_conversion — the test only needs *some* working PDF
#                        pipeline: local soffice or a reachable converter.
HAS_SOFFICE = shutil.which("soffice") is not None
USES_PDF_CONVERTER = bool(os.environ.get("PDF_CONVERTER_URL"))

requires_soffice = pytest.mark.skipif(
    not HAS_SOFFICE, reason="LibreOffice (soffice) not available"
)

requires_pdf_conversion = pytest.mark.skipif(
    not (HAS_SOFFICE or USES_PDF_CONVERTER),
    reason="no PDF pipeline: no soffice on PATH and no PDF_CONVERTER_URL",
)


@pytest.fixture(scope="function")
def db_engine():
    """Create a fresh in-memory SQLite database for each test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Yield a database session bound to the in-memory engine."""
    testing_session_local = sessionmaker(
        autocommit=False, autoflush=False, bind=db_engine
    )
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session):
    """FastAPI TestClient with the DB dependency overridden to use the test session."""

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── Shared auth fixtures ──────────────────────
@pytest.fixture()
def auth_headers(client):
    """Register a user and return Authorization headers with a valid JWT."""
    response = client.post(
        "/api/auth/register",
        json={"email": "testuser@test.com", "password": "password123"},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def second_auth_headers(client):
    """Register a second user and return their auth headers (for authz tests)."""
    response = client.post(
        "/api/auth/register",
        json={"email": "seconduser@test.com", "password": "password123"},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def budget(client, auth_headers):
    """Create a budget and return the response dict."""
    response = client.post(
        "/api/budgets/",
        json={"month": 7, "year": 2026},
        headers=auth_headers,
    )
    return response.json()


@pytest.fixture()
def budget_with_data(client, auth_headers, budget):
    """Create a budget with income, a category, and an expense item.

    Returns a dict with budget_id, income_id, category_id, item_id.
    """
    bid = budget["id"]

    # Add income
    r = client.post(
        f"/api/budgets/{bid}/income",
        json={
            "label": "Einkommen",
            "projected_amount": "2500",
            "actual_amount": "2500",
        },
        headers=auth_headers,
    )
    income_id = r.json()["id"]

    # Add category
    r = client.post(
        f"/api/budgets/{bid}/categories",
        json={"name": "Wohnen", "sort_order": 0},
        headers=auth_headers,
    )
    category_id = r.json()["id"]

    # Add expense item
    r = client.post(
        f"/api/categories/{category_id}/items",
        json={"label": "Miete", "projected_cost": "900", "actual_cost": "850"},
        headers=auth_headers,
    )
    item_id = r.json()["id"]

    return {
        "budget_id": bid,
        "income_id": income_id,
        "category_id": category_id,
        "item_id": item_id,
    }
