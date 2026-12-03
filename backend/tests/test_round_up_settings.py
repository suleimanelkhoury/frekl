"""Tests for the round-up target setting.

The setting is a category/row name pair stored on the user; it must
exist in at least one of their budgets (case-insensitive). Nulls mean
the built-in default (MSCI World row in the investments category).
"""

import pytest


@pytest.fixture()
def investment_data(client, auth_headers):
    """A December 2026 budget with an Investments category holding an
    MSCI World row and an ETF row."""
    budget = client.post(
        "/api/budgets/",
        json={"month": 12, "year": 2026},
        headers=auth_headers,
    ).json()
    category = client.post(
        f"/api/budgets/{budget['id']}/categories",
        json={"name": "Investments", "sort_order": 0},
        headers=auth_headers,
    ).json()
    for label, actual in (("MSCI World", "10"), ("ETF", "20")):
        client.post(
            f"/api/categories/{category['id']}/items",
            json={
                "label": label,
                "projected_cost": "10",
                "actual_cost": actual,
            },
            headers=auth_headers,
        )
    return {"budget_id": budget["id"], "category_id": category["id"]}


class TestReadRoundUpSetting:
    def test_default_is_null(self, client, auth_headers):
        """A fresh user has no target — the built-in default applies."""
        response = client.get("/api/settings/round-up", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == {"category_name": None, "row_label": None}

    def test_requires_auth(self, client):
        assert client.get("/api/settings/round-up").status_code == 401


class TestRoundUpRows:
    def test_lists_labels_of_the_chosen_category(
        self, client, auth_headers, investment_data
    ):
        response = client.get(
            "/api/settings/round-up/rows",
            params={"category_name": "Investments"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json() == ["ETF", "MSCI World"]

    def test_match_is_case_insensitive(self, client, auth_headers, investment_data):
        response = client.get(
            "/api/settings/round-up/rows",
            params={"category_name": "investments"},
            headers=auth_headers,
        )
        assert response.json() == ["ETF", "MSCI World"]

    def test_unknown_category_lists_nothing(
        self, client, auth_headers, investment_data
    ):
        response = client.get(
            "/api/settings/round-up/rows",
            params={"category_name": "Ghost"},
            headers=auth_headers,
        )
        assert response.json() == []

    def test_requires_auth(self, client):
        response = client.get(
            "/api/settings/round-up/rows", params={"category_name": "x"}
        )
        assert response.status_code == 401


class TestUpdateRoundUpSetting:
    def test_set_valid_target(self, client, auth_headers, investment_data):
        response = client.put(
            "/api/settings/round-up",
            json={"category_name": "Investments", "row_label": "ETF"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json() == {
            "category_name": "Investments",
            "row_label": "ETF",
        }
        # persisted
        read_back = client.get("/api/settings/round-up", headers=auth_headers).json()
        assert read_back["row_label"] == "ETF"

    def test_set_is_case_insensitive_and_stores_given_spelling(
        self, client, auth_headers, investment_data
    ):
        response = client.put(
            "/api/settings/round-up",
            json={"category_name": "investments", "row_label": "msci world"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["category_name"] == "investments"
        assert data["row_label"] == "msci world"

    def test_rejects_unknown_category(self, client, auth_headers, investment_data):
        response = client.put(
            "/api/settings/round-up",
            json={"category_name": "Ghost", "row_label": "MSCI World"},
            headers=auth_headers,
        )
        assert response.status_code == 400

    def test_rejects_row_outside_the_category(
        self, client, auth_headers, investment_data
    ):
        """The row must exist WITHIN the chosen category."""
        response = client.put(
            "/api/settings/round-up",
            json={"category_name": "Investments", "row_label": "Rent"},
            headers=auth_headers,
        )
        assert response.status_code == 400

    def test_isolated_between_users(
        self, client, auth_headers, second_auth_headers, investment_data
    ):
        """The second user has no budgets — the same pair is invalid for
        them even though it exists for the first user."""
        ok = client.put(
            "/api/settings/round-up",
            json={"category_name": "Investments", "row_label": "ETF"},
            headers=auth_headers,
        )
        assert ok.status_code == 200

        rejected = client.put(
            "/api/settings/round-up",
            json={"category_name": "Investments", "row_label": "ETF"},
            headers=second_auth_headers,
        )
        assert rejected.status_code == 400


class TestResetRoundUpSetting:
    def test_reset_after_set(self, client, auth_headers, investment_data):
        client.put(
            "/api/settings/round-up",
            json={"category_name": "Investments", "row_label": "ETF"},
            headers=auth_headers,
        )
        response = client.delete("/api/settings/round-up", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == {"category_name": None, "row_label": None}

        read_back = client.get("/api/settings/round-up", headers=auth_headers).json()
        assert read_back == {"category_name": None, "row_label": None}

    def test_reset_requires_auth(self, client):
        assert client.delete("/api/settings/round-up").status_code == 401
