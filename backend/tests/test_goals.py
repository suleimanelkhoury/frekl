"""Tests for the savings goals API — CRUD and windowed tracking.

Every goal is tracked: progress is the sum of actual amounts booked in
the goal's category (case-insensitive) across the user's budgets,
inside the goal's start–end window.
"""

import pytest


@pytest.fixture()
def investment_data(client, auth_headers):
    """Two budgets (Nov + Dec 2026) with an 'Investitionen' category.

    Nov: MSCI World 300 actual, ETF 200 actual. Dec: MSCI World 500 actual.
    """
    ids = {}
    for month, amounts in (
        (11, [("MSCI World", "300"), ("ETF", "200")]),
        (12, [("MSCI World", "500")]),
    ):
        budget = client.post(
            "/api/budgets/",
            json={"month": month, "year": 2026},
            headers=auth_headers,
        ).json()
        ids[f"{'nov' if month == 11 else 'dec'}_budget_id"] = budget["id"]
        category = client.post(
            f"/api/budgets/{budget['id']}/categories",
            json={"name": "Investitionen", "sort_order": 0},
            headers=auth_headers,
        ).json()
        if month == 11:
            ids["category_id"] = category["id"]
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
    """A valid tracked-goal payload spanning all seeded months."""
    payload = {
        "name": "Invest more",
        "target_amount": "2000",
        "category_name": "Investitionen",
        "start_date": "2026-01-01",
        "end_date": "2027-12-31",
    }
    payload.update(overrides)
    return payload


@pytest.fixture()
def goal(client, auth_headers, investment_data):
    """Create a tracked goal over the seeded window; returns the dict."""
    response = client.post("/api/goals", json=make_goal_payload(), headers=auth_headers)
    assert response.status_code == 201
    return response.json()


class TestGoalCreate:
    def test_create_goal_starts_from_booked_data(
        self, client, auth_headers, investment_data
    ):
        """A new goal immediately reflects what the window already holds."""
        response = client.post(
            "/api/goals", json=make_goal_payload(), headers=auth_headers
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Invest more"
        assert data["category_name"] == "Investitionen"
        assert data["target_amount"] == "2000.00"
        assert data["start_date"] == "2026-01-01"
        assert data["end_date"] == "2027-12-31"
        assert data["current_amount"] == "1000.00"  # 300 + 200 + 500
        assert data["remaining"] == "1000.00"
        assert data["progress"] == pytest.approx(0.5)

    def test_create_goal_requires_category(self, client, auth_headers):
        """A goal without a tracked category is rejected."""
        payload = make_goal_payload()
        del payload["category_name"]
        response = client.post("/api/goals", json=payload, headers=auth_headers)
        assert response.status_code == 422

    def test_create_goal_requires_window(self, client, auth_headers):
        """Both window bounds are required."""
        payload = make_goal_payload()
        del payload["start_date"]
        assert (
            client.post("/api/goals", json=payload, headers=auth_headers).status_code
            == 422
        )
        payload = make_goal_payload()
        del payload["end_date"]
        assert (
            client.post("/api/goals", json=payload, headers=auth_headers).status_code
            == 422
        )

    def test_create_goal_rejects_zero_target(self, client, auth_headers):
        """A zero/negative target is meaningless and rejected."""
        response = client.post(
            "/api/goals",
            json=make_goal_payload(target_amount="0"),
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_create_goal_rejects_empty_name(self, client, auth_headers):
        response = client.post(
            "/api/goals",
            json=make_goal_payload(name=""),
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_create_goal_requires_auth(self, client):
        response = client.post("/api/goals", json=make_goal_payload())
        assert response.status_code == 401


class TestGoalList:
    def test_list_returns_own_goals(self, client, auth_headers, goal):
        response = client.get("/api/goals", headers=auth_headers)
        assert response.status_code == 200
        goals = response.json()
        assert len(goals) == 1
        assert goals[0]["name"] == "Invest more"
        assert goals[0]["current_amount"] == "1000.00"

    def test_list_isolated_between_users(
        self, client, auth_headers, second_auth_headers, goal
    ):
        """Another user's goals are invisible — list and by-ID updates."""
        other = client.get("/api/goals", headers=second_auth_headers)
        assert other.status_code == 200
        assert other.json() == []

        response = client.put(
            f"/api/goals/{goal['id']}",
            json={"name": "Mine now"},
            headers=second_auth_headers,
        )
        assert response.status_code == 403

    def test_list_requires_auth(self, client):
        assert client.get("/api/goals").status_code == 401


class TestGoalUpdate:
    def test_update_fields(self, client, auth_headers, goal):
        response = client.put(
            f"/api/goals/{goal['id']}",
            json={"name": "Japan trip", "target_amount": "2500.50"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Japan trip"
        assert data["target_amount"] == "2500.50"
        # window and category untouched
        assert data["start_date"] == "2026-01-01"
        assert data["end_date"] == "2027-12-31"
        assert data["category_name"] == "Investitionen"

    def test_update_window_recomputes_progress(self, client, auth_headers, goal):
        """Narrowing the window to December changes the tracked sum."""
        response = client.put(
            f"/api/goals/{goal['id']}",
            json={"start_date": "2026-12-01", "end_date": "2026-12-31"},
            headers=auth_headers,
        )
        data = response.json()
        assert data["current_amount"] == "500.00"
        assert data["progress"] == pytest.approx(0.25)

    def test_update_category_recomputes(self, client, auth_headers, goal):
        """Pointing the goal at another category re-reads its sums."""
        # A different category with 40 booked in October (the fixture
        # already owns November and December, and budgets are unique per
        # month).
        budget = client.post(
            "/api/budgets/",
            json={"month": 10, "year": 2026},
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
        response = client.put(
            f"/api/goals/{goal['id']}",
            json={"category_name": "Notgivung"},
            headers=auth_headers,
        )
        assert response.json()["current_amount"] == "40.00"

    def test_update_ignores_explicit_nulls(self, client, auth_headers, goal):
        """A goal always keeps window and category — nulls are not applied."""
        response = client.put(
            f"/api/goals/{goal['id']}",
            json={
                "name": "Still tracked",
                "category_name": None,
                "start_date": None,
                "end_date": None,
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Still tracked"
        assert data["category_name"] == "Investitionen"
        assert data["start_date"] == "2026-01-01"
        assert data["end_date"] == "2027-12-31"

    def test_update_missing_goal_404(self, client, auth_headers):
        response = client.put(
            "/api/goals/99999",
            json={"name": "Ghost"},
            headers=auth_headers,
        )
        assert response.status_code == 404


class TestTrackedSums:
    def test_window_bounds_filter_budget_months(
        self, client, auth_headers, investment_data
    ):
        """Only budget months inside [start, end] count."""
        # December only → 500 (Nov excluded)
        response = client.post(
            "/api/goals",
            json=make_goal_payload(
                name="December only",
                start_date="2026-12-01",
                end_date="2026-12-31",
            ),
            headers=auth_headers,
        )
        assert response.json()["current_amount"] == "500.00"

        # November only → 500 (300 + 200)
        response = client.post(
            "/api/goals",
            json=make_goal_payload(
                name="November only",
                start_date="2026-01-01",
                end_date="2026-11-30",
            ),
            headers=auth_headers,
        )
        assert response.json()["current_amount"] == "500.00"

    def test_progress_can_exceed_target(self, client, auth_headers, goal):
        """Overfilling a goal is allowed — progress goes past 1.0."""
        response = client.put(
            f"/api/goals/{goal['id']}",
            json={"target_amount": "800"},
            headers=auth_headers,
        )
        data = response.json()
        assert data["progress"] == pytest.approx(1.25)
        assert data["remaining"] == "-200.00"

    def test_case_insensitive_category_match(
        self, client, auth_headers, investment_data
    ):
        response = client.post(
            "/api/goals",
            json=make_goal_payload(category_name="investitionen"),
            headers=auth_headers,
        )
        assert response.json()["current_amount"] == "1000.00"

    def test_other_users_data_never_counts(
        self, client, auth_headers, second_auth_headers, investment_data
    ):
        """Tracking sums only the goal owner's budgets."""
        client.post(
            "/api/goals",
            json=make_goal_payload(),
            headers=second_auth_headers,
        )
        data = client.get("/api/goals", headers=second_auth_headers).json()[0]
        assert data["current_amount"] == "0.00"

    def test_category_names_endpoint(
        self, client, auth_headers, second_auth_headers, investment_data
    ):
        """Distinct names across the user's budgets, isolated per user."""
        response = client.get("/api/goals/category-names", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == ["Investitionen"]

        other = client.get("/api/goals/category-names", headers=second_auth_headers)
        assert other.json() == []


class TestGoalDelete:
    def test_delete_goal(self, client, auth_headers, goal):
        """Deleting a goal removes only the goal — budget data is untouched."""
        response = client.delete(f"/api/goals/{goal['id']}", headers=auth_headers)
        assert response.status_code == 204

        remaining = client.get("/api/goals", headers=auth_headers).json()
        assert remaining == []

        # The tracked category's data is still there (goal reads only).
        names = client.get("/api/goals/category-names", headers=auth_headers).json()
        assert names == ["Investitionen"]

    def test_delete_missing_goal_404(self, client, auth_headers):
        assert (
            client.delete("/api/goals/99999", headers=auth_headers).status_code == 404
        )
