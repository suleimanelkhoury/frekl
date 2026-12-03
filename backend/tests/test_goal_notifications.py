"""Tests for goal-reached notifications.

Detection runs inside the goals endpoints and before every
notifications read: any goal whose computed progress reaches 100%
gets one record (per year for yearly goals), idempotently, with
name/target snapshotted at detection time.
"""

import pytest


@pytest.fixture()
def investments(client, auth_headers):
    """A December 2026 budget with an Investments category holding an
    MSCI World row (projected/actual 0 — tests book onto it)."""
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
    item = client.post(
        f"/api/categories/{category['id']}/items",
        json={
            "label": "MSCI World",
            "projected_cost": "0",
            "actual_cost": "0",
        },
        headers=auth_headers,
    ).json()
    return {
        "budget_id": budget["id"],
        "category_id": category["id"],
        "item_id": item["id"],
    }


def _book(client, auth_headers, item_id, actual):
    response = client.put(
        f"/api/items/{item_id}",
        json={"actual_cost": actual},
        headers=auth_headers,
    )
    assert response.status_code == 200, response.text


def _savings_goal(client, auth_headers, target="100"):
    return client.post(
        "/api/goals",
        json={
            "name": "Emergency fund",
            "target_amount": target,
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "category_name": "Investments",
        },
        headers=auth_headers,
    ).json()


def _yearly_goal(client, auth_headers, target="100"):
    return client.post(
        "/api/yearly-goals",
        json={
            "name": "Invest every year",
            "target_amount": target,
            "category_name": "Investments",
        },
        headers=auth_headers,
    ).json()


class TestSavingsDetection:
    def test_no_notification_below_target(self, client, auth_headers, investments):
        _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "99")
        client.get("/api/goals", headers=auth_headers)
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert rows == []

    def test_notification_when_reached(self, client, auth_headers, investments):
        _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        client.get("/api/goals", headers=auth_headers)  # detector hook
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 1
        row = rows[0]
        assert row["goal_kind"] == "savings"
        assert row["year"] is None
        assert row["name"] == "Emergency fund"
        assert row["target_amount"] == "100.00"
        assert row["read_at"] is None

    def test_detected_on_notifications_read_alone(
        self, client, auth_headers, investments
    ):
        """The bell catches up without visiting the goals page."""
        _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 1

    def test_created_goal_already_reached_fires(
        self, client, auth_headers, investments
    ):
        _book(client, auth_headers, investments["item_id"], "40")
        _savings_goal(client, auth_headers, target="40")
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 1

    def test_idempotent_no_duplicates(self, client, auth_headers, investments):
        _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        for _ in range(3):
            client.get("/api/goals", headers=auth_headers)
            client.get("/api/notifications", headers=auth_headers)
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 1

    def test_overfilled_fires_once(self, client, auth_headers, investments):
        _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "150")
        client.get("/api/goals", headers=auth_headers)
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 1

    def test_lowering_target_reaches(self, client, auth_headers, investments):
        goal = _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "50")
        assert client.get("/api/notifications", headers=auth_headers).json() == []
        client.put(
            f"/api/goals/{goal['id']}",
            json={"target_amount": "50"},
            headers=auth_headers,
        )
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 1
        assert rows[0]["target_amount"] == "50.00"

    def test_snapshot_survives_goal_deletion(self, client, auth_headers, investments):
        goal = _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        client.get("/api/goals", headers=auth_headers)
        client.delete(f"/api/goals/{goal['id']}", headers=auth_headers)
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 1
        assert rows[0]["name"] == "Emergency fund"
        assert rows[0]["goal_id"] == goal["id"]


class TestYearlyDetection:
    def test_one_record_per_reached_year(self, client, auth_headers, investments):
        _yearly_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 1
        assert rows[0]["goal_kind"] == "yearly"
        assert rows[0]["year"] == 2026

    def test_second_year_reached_later(self, client, auth_headers, investments):
        """Booking the next year adds a second record for the same goal."""
        _yearly_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        budget27 = client.post(
            "/api/budgets/",
            json={"month": 1, "year": 2027},
            headers=auth_headers,
        ).json()
        category27 = client.post(
            f"/api/budgets/{budget27['id']}/categories",
            json={"name": "Investments", "sort_order": 0},
            headers=auth_headers,
        ).json()
        item27 = client.post(
            f"/api/categories/{category27['id']}/items",
            json={
                "label": "MSCI World",
                "projected_cost": "0",
                "actual_cost": "0",
            },
            headers=auth_headers,
        ).json()
        _book(client, auth_headers, item27["id"], "100")
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert {r["year"] for r in rows} == {2026, 2027}
        assert len(rows) == 2
        assert all(r["goal_kind"] == "yearly" for r in rows)


class TestReadState:
    def test_unread_count_and_read_all(self, client, auth_headers, investments):
        _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        client.get("/api/goals", headers=auth_headers)
        count = client.get(
            "/api/notifications/unread-count", headers=auth_headers
        ).json()
        assert count == {"unread": 1}
        marked = client.post("/api/notifications/read-all", headers=auth_headers).json()
        assert marked == {"unread": 0}
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert rows[0]["read_at"] is not None
        # idempotent
        again = client.post("/api/notifications/read-all", headers=auth_headers).json()
        assert again == {"unread": 0}

    def test_mark_one_read_keeps_others(self, client, auth_headers, investments):
        _savings_goal(client, auth_headers)
        _yearly_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 2
        target = next(r for r in rows if r["goal_kind"] == "savings")
        client.post(f"/api/notifications/{target['id']}/read", headers=auth_headers)
        count = client.get(
            "/api/notifications/unread-count", headers=auth_headers
        ).json()
        assert count == {"unread": 1}


class TestAuthAndIsolation:
    def test_requires_auth(self, client):
        assert client.get("/api/notifications").status_code == 401
        assert client.get("/api/notifications/unread-count").status_code == 401
        assert client.post("/api/notifications/read-all").status_code == 401
        assert client.post("/api/notifications/1/read").status_code == 401

    def test_isolated_between_users(
        self, client, auth_headers, second_auth_headers, investments
    ):
        _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        client.get("/api/goals", headers=auth_headers)
        assert (
            client.get("/api/notifications", headers=second_auth_headers).json() == []
        )

    def test_cannot_touch_foreign_notification(
        self, client, auth_headers, second_auth_headers, investments
    ):
        _savings_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        rows = client.get("/api/notifications", headers=auth_headers).json()
        foreign = rows[0]["id"]
        assert (
            client.post(
                f"/api/notifications/{foreign}/read",
                headers=second_auth_headers,
            ).status_code
            == 403
        )
