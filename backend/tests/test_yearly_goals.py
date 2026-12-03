"""Tests for the yearly goals API — CRUD and per-year breakdown.

A yearly goal is one repeating definition: it is shown for every year
in the user's budget range (always including the current year), each
year's progress being the sum of actual amounts booked in the tracked
category across that year's budgets.
"""

from datetime import date

import pytest


@pytest.fixture()
def investment_data(client, auth_headers):
    """Nov + Dec 2026 budgets with an 'Investitionen' category.

    Nov: MSCI World 300 actual, ETF 200 actual. Dec: MSCI World 500 actual.
    A January 2027 budget adds another 100 (2027's year sum).
    """
    ids = {}
    for month, year, amounts in (
        (11, 2026, [("MSCI World", "300"), ("ETF", "200")]),
        (12, 2026, [("MSCI World", "500")]),
        (1, 2027, [("MSCI World", "100")]),
    ):
        budget = client.post(
            "/api/budgets/",
            json={"month": month, "year": year},
            headers=auth_headers,
        ).json()
        category = client.post(
            f"/api/budgets/{budget['id']}/categories",
            json={"name": "Investitionen", "sort_order": 0},
            headers=auth_headers,
        ).json()
        for label, actual in amounts:
            client.post(
                f"/api/categories/{category['id']}/items",
                json={
                    "label": label,
                    "projected_cost": "100",
                    "actual_cost": actual,
                },
                headers=auth_headers,
            )
    return ids


def make_goal_payload(**overrides):
    payload = {
        "name": "Invest 2k every year",
        "target_amount": "2000",
        "category_name": "Investitionen",
    }
    payload.update(overrides)
    return payload


def years_by_year(goal_json):
    """The goal's year breakdown keyed by year."""
    return {y["year"]: y for y in goal_json["years"]}


@pytest.fixture()
def goal(client, auth_headers, investment_data):
    response = client.post(
        "/api/yearly-goals", json=make_goal_payload(), headers=auth_headers
    )
    assert response.status_code == 201
    return response.json()


class TestYearlyGoalCreate:
    def test_create_shows_every_budget_year(
        self, client, auth_headers, investment_data
    ):
        """One definition, one progress entry per year of the span."""
        response = client.post(
            "/api/yearly-goals",
            json=make_goal_payload(),
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Invest 2k every year"
        assert data["category_name"] == "Investitionen"
        # Budgets span 2026–2027; the current year (2026) is included.
        years = years_by_year(data)
        assert sorted(years) == [2026, 2027]
        assert years[2026]["current_amount"] == "1000.00"  # 300+200+500
        assert years[2026]["progress"] == pytest.approx(0.5)
        assert years[2027]["current_amount"] == "100.00"
        assert years[2027]["remaining"] == "1900.00"

    def test_year_span_includes_current_year(
        self, client, auth_headers, investment_data
    ):
        """A year without budgets still shows (at zero) — the goal is a
        standing annual target, not only a history view."""
        goal = client.post(
            "/api/yearly-goals",
            json=make_goal_payload(),
            headers=auth_headers,
        ).json()
        assert date.today().year in years_by_year(goal)

    def test_requires_category(self, client, auth_headers):
        payload = make_goal_payload()
        del payload["category_name"]
        response = client.post("/api/yearly-goals", json=payload, headers=auth_headers)
        assert response.status_code == 422

    def test_rejects_zero_target(self, client, auth_headers):
        response = client.post(
            "/api/yearly-goals",
            json=make_goal_payload(target_amount="0"),
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_requires_auth(self, client):
        assert (
            client.post("/api/yearly-goals", json=make_goal_payload()).status_code
            == 401
        )


class TestYearlyGoalList:
    def test_list_returns_definitions_with_breakdown(
        self, client, auth_headers, investment_data
    ):
        client.post(
            "/api/yearly-goals",
            json=make_goal_payload(),
            headers=auth_headers,
        )
        goals = client.get("/api/yearly-goals", headers=auth_headers).json()
        assert len(goals) == 1
        years = years_by_year(goals[0])
        assert years[2026]["current_amount"] == "1000.00"
        assert years[2027]["current_amount"] == "100.00"

    def test_list_isolated_between_users(
        self, client, auth_headers, second_auth_headers, goal
    ):
        other = client.get("/api/yearly-goals", headers=second_auth_headers)
        assert other.json() == []

        response = client.put(
            f"/api/yearly-goals/{goal['id']}",
            json={"name": "Mine now"},
            headers=second_auth_headers,
        )
        assert response.status_code == 403


class TestYearlyGoalUpdate:
    def test_update_fields(self, client, auth_headers, goal):
        response = client.put(
            f"/api/yearly-goals/{goal['id']}",
            json={"name": "Invest 3k every year", "target_amount": "3000"},
            headers=auth_headers,
        )
        data = response.json()
        assert data["name"] == "Invest 3k every year"
        assert data["target_amount"] == "3000.00"
        # Every year's remaining recomputes against the new target.
        years = years_by_year(data)
        assert years[2026]["remaining"] == "2000.00"
        assert years[2027]["remaining"] == "2900.00"

    def test_update_category_recomputes_all_years(
        self, client, auth_headers, investment_data
    ):
        """Pointing the goal at another category re-reads every year."""
        budget = client.post(
            "/api/budgets/",
            json={"month": 3, "year": 2026},
            headers=auth_headers,
        ).json()
        cat = client.post(
            f"/api/budgets/{budget['id']}/categories",
            json={"name": "Notgivung", "sort_order": 1},
            headers=auth_headers,
        ).json()
        client.post(
            f"/api/categories/{cat['id']}/items",
            json={"label": "Topf", "projected_cost": "50", "actual_cost": "40"},
            headers=auth_headers,
        )
        goal = client.post(
            "/api/yearly-goals",
            json=make_goal_payload(),
            headers=auth_headers,
        ).json()
        response = client.put(
            f"/api/yearly-goals/{goal['id']}",
            json={"category_name": "Notgivung"},
            headers=auth_headers,
        )
        years = years_by_year(response.json())
        assert years[2026]["current_amount"] == "40.00"
        assert years[2027]["current_amount"] == "0.00"

    def test_update_ignores_explicit_nulls(self, client, auth_headers, goal):
        response = client.put(
            f"/api/yearly-goals/{goal['id']}",
            json={"category_name": None},
            headers=auth_headers,
        )
        assert response.json()["category_name"] == "Investitionen"

    def test_update_missing_goal_404(self, client, auth_headers):
        response = client.put(
            "/api/yearly-goals/99999",
            json={"name": "Ghost"},
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestYearlyGoalDelete:
    def test_delete_goal(self, client, auth_headers, goal):
        response = client.delete(
            f"/api/yearly-goals/{goal['id']}", headers=auth_headers
        )
        assert response.status_code == 204
        assert client.get("/api/yearly-goals", headers=auth_headers).json() == []

    def test_delete_missing_goal_404(self, client, auth_headers):
        assert (
            client.delete("/api/yearly-goals/99999", headers=auth_headers).status_code
            == 404
        )
