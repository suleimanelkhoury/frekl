"""Tests for goal-reached notifications.

Detection runs inside the goals endpoints and before every
notifications read: any goal whose computed progress reaches 100%
gets one record (per year for yearly goals), idempotently, with
name/target snapshotted at detection time. Recorded goals are skipped
before any aggregation — see TestDetectionEfficiency.
"""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

import app.services.notifications as notifications_service
from app.models.user import User
from app.services.goals import progress_ratio, year_span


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


class TestDetectionEfficiency:
    def test_recorded_goals_are_skipped_before_aggregation(
        self, client, auth_headers, investments, monkeypatch
    ):
        """Once every reached goal/year has its record, a detection
        pass computes no sums at all — the per-minute bell poll stays
        free no matter how much budget data exists."""
        _savings_goal(client, auth_headers)
        _yearly_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        rows = client.get("/api/notifications", headers=auth_headers).json()
        assert len(rows) == 2  # savings + yearly 2026

        calls: list[tuple] = []
        real = notifications_service.tracked_sum

        def counting(*args, **kwargs):
            calls.append(args)
            return real(*args, **kwargs)

        monkeypatch.setattr(notifications_service, "tracked_sum", counting)
        client.get("/api/notifications", headers=auth_headers)
        client.get("/api/goals", headers=auth_headers)
        client.get("/api/yearly-goals", headers=auth_headers)
        assert calls == []

    def test_new_year_is_still_detected_after_records_exist(
        self, client, auth_headers, investments, monkeypatch
    ):
        """The skip list must not hide genuinely new reachings: booking
        a second year after 2026 is recorded still fires."""
        _yearly_goal(client, auth_headers)
        _book(client, auth_headers, investments["item_id"], "100")
        assert {
            r["year"]
            for r in client.get("/api/notifications", headers=auth_headers).json()
        } == {2026}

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


class TestPollCost:
    def test_no_goals_pay_only_the_count(self, client, auth_headers, db_engine):
        """The bell polls the unread count every minute. A user without
        goals pays exactly ONE notifications statement — the COUNT —
        never the skip-set row scan (that read needs goals to exist)."""
        from sqlalchemy import event

        statements: list[str] = []

        def record(_conn, _cursor, statement, *_args):
            statements.append(statement)

        event.listen(db_engine, "before_cursor_execute", record)
        try:
            assert client.get(
                "/api/notifications/unread-count", headers=auth_headers
            ).json() == {"unread": 0}
        finally:
            event.remove(db_engine, "before_cursor_execute", record)
        touches = [s for s in statements if "goal_notifications" in s]
        assert len(touches) == 1
        assert "count" in touches[0].lower()

    def test_with_goals_the_skip_set_is_read(
        self, client, auth_headers, db_engine, investments
    ):
        _savings_goal(client, auth_headers)
        from sqlalchemy import event

        statements: list[str] = []

        def record(_conn, _cursor, statement, *_args):
            statements.append(statement)

        event.listen(db_engine, "before_cursor_execute", record)
        try:
            client.get("/api/notifications/unread-count", headers=auth_headers)
        finally:
            event.remove(db_engine, "before_cursor_execute", record)
        touches = [s for s in statements if "goal_notifications" in s]
        # the skip-set projection + the COUNT
        assert len(touches) == 2


class TestHelpers:
    def test_progress_ratio_zero_target(self):
        assert progress_ratio(Decimal("50.00"), Decimal("0")) == 0.0

    def test_progress_ratio_rounds_like_the_api(self):
        assert progress_ratio(Decimal("1"), Decimal("3")) == 0.3333

    def test_progress_ratio_can_exceed_one(self):
        assert progress_ratio(Decimal("150"), Decimal("100")) == 1.5

    def test_year_span_without_budgets_is_the_current_year(
        self, client, auth_headers, db_session
    ):
        user = db_session.scalar(select(User).where(User.email == "testuser@test.com"))
        assert year_span(db_session, user.id) == (date.today().year,) * 2

    def test_year_span_bounds_budget_years(self, client, auth_headers, db_session):
        for year in (2025, 2027):
            client.post(
                "/api/budgets/",
                json={"month": 6, "year": year},
                headers=auth_headers,
            )
        user = db_session.scalar(select(User).where(User.email == "testuser@test.com"))
        assert year_span(db_session, user.id) == (2025, 2027)

    def test_year_span_always_includes_the_current_year(
        self, client, auth_headers, db_session
    ):
        client.post(
            "/api/budgets/",
            json={"month": 6, "year": 2027},
            headers=auth_headers,
        )
        user = db_session.scalar(select(User).where(User.email == "testuser@test.com"))
        assert year_span(db_session, user.id) == (date.today().year, 2027)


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
