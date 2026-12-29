"""Tests for budget CRUD endpoints."""


class TestBudgetCreate:
    """Tests for POST /api/budgets/."""

    def test_create_budget_success(self, client, auth_headers):
        """A logged-in user can create a budget."""
        response = client.post(
            "/api/budgets/",
            json={"month": 7, "year": 2026},
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["month"] == 7 and data["year"] == 2026
        assert data["month"] == 7
        assert data["year"] == 2026
        assert "id" in data
        assert "created_at" in data

    def test_create_budget_unauthorized(self, client):
        """Creating a budget without auth returns 401."""
        response = client.post(
            "/api/budgets/",
            json={"month": 1, "year": 2026},
        )
        assert response.status_code == 401

    def test_create_budget_invalid_month(self, client, auth_headers):
        """Month must be between 1 and 12."""
        response = client.post(
            "/api/budgets/",
            json={"month": 13, "year": 2026},
            headers=auth_headers,
        )
        assert response.status_code == 422

    def test_create_budget_without_title_field(self, client, auth_headers):
        """Budgets have no stored title — month/year alone create one."""
        response = client.post(
            "/api/budgets/",
            json={"month": 7, "year": 2026},
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["month"] == 7
        assert data["year"] == 2026
        assert "title" not in data

    def test_create_duplicate_month_rejected(self, client, auth_headers):
        """A user can have only one budget per (month, year) — 409."""
        first = client.post(
            "/api/budgets/",
            json={"month": 7, "year": 2026},
            headers=auth_headers,
        )
        assert first.status_code == 201

        duplicate = client.post(
            "/api/budgets/",
            json={"month": 7, "year": 2026},
            headers=auth_headers,
        )
        assert duplicate.status_code == 409
        message = duplicate.json()["error"]["message"]
        assert "July 2026" in message
        assert "already exists" in message

        budgets = client.get("/api/budgets/", headers=auth_headers).json()
        assert len(budgets) == 1

    def test_create_duplicate_month_german_message(self, client, auth_headers):
        """The conflict message follows Accept-Language (localized month)."""
        assert (
            client.post(
                "/api/budgets/",
                json={"month": 7, "year": 2026},
                headers=auth_headers,
            ).status_code
            == 201
        )
        duplicate = client.post(
            "/api/budgets/",
            json={"month": 7, "year": 2026},
            headers={**auth_headers, "Accept-Language": "de"},
        )
        assert duplicate.status_code == 409
        message = duplicate.json()["error"]["message"]
        assert "Juli 2026" in message
        assert "existiert bereits" in message

    def test_create_same_month_other_year_allowed(self, client, auth_headers):
        """The uniqueness rule is per (month, year), not per month."""
        for year in (2026, 2027):
            response = client.post(
                "/api/budgets/",
                json={"month": 7, "year": year},
                headers=auth_headers,
            )
            assert response.status_code == 201

    def test_create_same_month_other_user_allowed(
        self, client, auth_headers, second_auth_headers
    ):
        """Budgets are per user: another user may own the same month."""
        for headers in (auth_headers, second_auth_headers):
            response = client.post(
                "/api/budgets/",
                json={"month": 7, "year": 2026},
                headers=headers,
            )
            assert response.status_code == 201


class TestBudgetList:
    """Tests for GET /api/budgets/."""

    def test_list_budgets_empty(self, client, auth_headers):
        """A user with no budgets gets an empty list."""
        response = client.get("/api/budgets/", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == []

    def test_list_budgets_returns_only_own(
        self, client, auth_headers, second_auth_headers
    ):
        """A user only sees their own budgets, not other users'."""
        # User 1 creates a budget
        client.post(
            "/api/budgets/",
            json={"month": 7, "year": 2026},
            headers=auth_headers,
        )
        # User 2 creates a budget
        client.post(
            "/api/budgets/",
            json={"month": 8, "year": 2026},
            headers=second_auth_headers,
        )

        # User 1 sees only their budget
        response = client.get("/api/budgets/", headers=auth_headers)
        assert response.status_code == 200
        budgets = response.json()
        assert len(budgets) == 1
        assert budgets[0]["month"] == 7 and budgets[0]["year"] == 2026

    def test_list_budgets_sorted_by_date(self, client, auth_headers):
        """Budgets are sorted by year asc, then month asc, regardless of
        creation/insertion order."""
        for month, year in [
            (10, 2026),
            (5, 2026),
            (12, 2025),
            (1, 2026),
            (10, 2025),
        ]:
            res = client.post(
                "/api/budgets/",
                json={"month": month, "year": year},
                headers=auth_headers,
            )
            assert res.status_code == 201

        response = client.get("/api/budgets/", headers=auth_headers)
        assert response.status_code == 200
        months = [(b["year"], b["month"]) for b in response.json()]
        assert months == [
            (2025, 10),
            (2025, 12),
            (2026, 1),
            (2026, 5),
            (2026, 10),
        ]

    def test_list_budgets_sorted_when_added_late(self, client, auth_headers):
        """A budget added last does not appear after newer budgets."""
        client.post(
            "/api/budgets/",
            json={"month": 10, "year": 2025},
            headers=auth_headers,
        )
        client.post(
            "/api/budgets/",
            json={"month": 10, "year": 2026},
            headers=auth_headers,
        )
        # Add the missing budget last — it must sort chronologically
        client.post(
            "/api/budgets/",
            json={"month": 12, "year": 2025},
            headers=auth_headers,
        )

        response = client.get("/api/budgets/", headers=auth_headers)
        months = [(b["year"], b["month"]) for b in response.json()]
        assert months == [(2025, 10), (2025, 12), (2026, 10)]

    def test_list_budgets_unauthorized(self, client):
        response = client.get("/api/budgets/")
        assert response.status_code == 401


class TestBudgetGet:
    """Tests for GET /api/budgets/{id}."""

    def test_get_budget_with_details(self, client, auth_headers, budget_with_data):
        """Getting a budget returns nested categories, items, and income."""
        bid = budget_with_data["budget_id"]
        response = client.get(f"/api/budgets/{bid}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == bid
        assert len(data["incomes"]) == 1
        assert data["incomes"][0]["label"] == "Einkommen"
        assert len(data["categories"]) == 1
        assert data["categories"][0]["name"] == "Wohnen"
        assert len(data["categories"][0]["items"]) == 1
        assert data["categories"][0]["items"][0]["label"] == "Miete"

    def test_get_budget_not_found(self, client, auth_headers):
        """Getting a non-existent budget returns 404."""
        response = client.get("/api/budgets/99999", headers=auth_headers)
        assert response.status_code == 404

    def test_get_budget_forbidden(
        self, client, auth_headers, second_auth_headers, budget
    ):
        """A user cannot get another user's budget (403)."""
        response = client.get(
            f"/api/budgets/{budget['id']}", headers=second_auth_headers
        )
        assert response.status_code == 403


class TestBudgetUpdate:
    """Tests for PUT /api/budgets/{id}."""

    def test_update_budget_title_rejected(self, client, auth_headers, budget):
        """There is no stored title — sending one changes nothing (the
        field is ignored like any unknown key, month/year stay intact)."""
        response = client.put(
            f"/api/budgets/{budget['id']}",
            json={"title": "Updated Title"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["month"] == budget["month"]
        assert response.json()["year"] == budget["year"]

    def test_update_budget_partial(self, client, auth_headers, budget):
        """Partial updates only change provided fields."""
        response = client.put(
            f"/api/budgets/{budget['id']}",
            json={"month": 12},
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert response.json()["month"] == 12
        assert response.json()["year"] == budget["year"]

    def test_update_budget_into_existing_month_rejected(
        self, client, auth_headers, budget
    ):
        """Moving a budget onto a month that already has one returns 409
        and leaves the budget untouched."""
        aug = client.post(
            "/api/budgets/",
            json={"month": 8, "year": 2026},
            headers=auth_headers,
        )
        assert aug.status_code == 201

        response = client.put(
            f"/api/budgets/{budget['id']}",
            json={"month": 8},
            headers=auth_headers,
        )
        assert response.status_code == 409
        assert "August 2026" in response.json()["error"]["message"]

        current = client.get(
            f"/api/budgets/{budget['id']}", headers=auth_headers
        ).json()
        assert current["month"] == 7 and current["year"] == 2026

    def test_update_budget_into_existing_year_rejected(
        self, client, auth_headers, budget
    ):
        """The collision check combines the current month with the new
        year (July 2026 → July 2025 collides with an existing July 2025)."""
        other = client.post(
            "/api/budgets/",
            json={"month": 7, "year": 2025},
            headers=auth_headers,
        )
        assert other.status_code == 201

        response = client.put(
            f"/api/budgets/{budget['id']}",
            json={"year": 2025},
            headers=auth_headers,
        )
        assert response.status_code == 409
        current = client.get(
            f"/api/budgets/{budget['id']}", headers=auth_headers
        ).json()
        assert current["year"] == 2026

    def test_update_budget_same_month_allowed(self, client, auth_headers, budget):
        """Saving a budget without changing its month/year is not a conflict."""
        response = client.put(
            f"/api/budgets/{budget['id']}",
            json={"month": budget["month"], "year": budget["year"]},
            headers=auth_headers,
        )
        assert response.status_code == 200

    def test_update_budget_not_found(self, client, auth_headers):
        """Updating a non-existent budget returns 404."""
        response = client.put(
            "/api/budgets/99999",
            json={"month": 12},
            headers=auth_headers,
        )
        assert response.status_code == 404

    def test_update_budget_forbidden(
        self, client, auth_headers, second_auth_headers, budget
    ):
        """A user cannot update another user's budget (403)."""
        response = client.put(
            f"/api/budgets/{budget['id']}",
            json={"month": 12},
            headers=second_auth_headers,
        )
        assert response.status_code == 403


class TestBudgetDelete:
    """Tests for DELETE /api/budgets/{id}."""

    def test_delete_budget_success(self, client, auth_headers, budget):
        """Deleting a budget returns 204."""
        response = client.delete(f"/api/budgets/{budget['id']}", headers=auth_headers)
        assert response.status_code == 204

        # Verify it's gone
        response = client.get(f"/api/budgets/{budget['id']}", headers=auth_headers)
        assert response.status_code == 404

    def test_delete_budget_cascades(self, client, auth_headers, budget_with_data):
        """Deleting a budget removes its categories, items, and income."""
        bid = budget_with_data["budget_id"]
        cid = budget_with_data["category_id"]
        iid = budget_with_data["income_id"]

        # Delete the budget
        response = client.delete(f"/api/budgets/{bid}", headers=auth_headers)
        assert response.status_code == 204

        # Category should be gone (use PUT since there's no GET for individual categories)
        response = client.put(
            f"/api/categories/{cid}",
            json={"name": "X"},
            headers=auth_headers,
        )
        assert response.status_code == 404

        # Income should be gone
        response = client.put(
            f"/api/income/{iid}",
            json={"label": "X"},
            headers=auth_headers,
        )
        assert response.status_code == 404

    def test_delete_budget_not_found(self, client, auth_headers):
        """Deleting a non-existent budget returns 404."""
        response = client.delete("/api/budgets/99999", headers=auth_headers)
        assert response.status_code == 404

    def test_delete_budget_forbidden(
        self, client, auth_headers, second_auth_headers, budget
    ):
        """A user cannot delete another user's budget (403)."""
        response = client.delete(
            f"/api/budgets/{budget['id']}", headers=second_auth_headers
        )
        assert response.status_code == 403
