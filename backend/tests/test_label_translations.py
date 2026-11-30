"""Tests for the label-translations feature.

Row labels are user data, stored English-canonical; the translations
feature adds optional *display* translations for the German UI and the
German export:

- CRUD via /api/label-translations (upsert by normalized label,
  per-user scoping)
- The German export translates item/income labels (built-in
  dictionary + user overrides); untranslated labels pass through and
  the English export shows the stored names as-is
- /used-labels — every distinct label the user entered, with its
  current display name
"""

from io import BytesIO

from openpyxl import load_workbook

from app.services.excel_export import build_budget_excel


def _create_budget_with_income_and_items(client, auth_headers):
    """Budget with income rows and two items: "Rent" (translatable to
    German) and "CsFloat" (brand name — no translation)."""
    r = client.post(
        "/api/budgets/",
        json={"title": "July 2026", "month": 7, "year": 2026},
        headers=auth_headers,
    )
    bid = r.json()["id"]

    for label, soll, ist in (
        ("Salary", 2500, 2500),
        ("Extra", 300, 450),
    ):
        client.post(
            f"/api/budgets/{bid}/income",
            json={"label": label, "projected_amount": soll, "actual_amount": ist},
            headers=auth_headers,
        )

    cat = client.post(
        f"/api/budgets/{bid}/categories",
        json={"name": "Housing", "sort_order": 0},
        headers=auth_headers,
    ).json()
    for label, soll, ist in (
        ("Rent", 595, 595),
        ("CsFloat", 10, 12),
    ):
        client.post(
            f"/api/categories/{cat['id']}/items",
            json={
                "label": label,
                "projected_cost": soll,
                "actual_cost": ist,
            },
            headers=auth_headers,
        )
    return bid


class TestLabelTranslationCrud:
    """CRUD via /api/label-translations."""

    def test_create_list_update_delete(self, client, auth_headers):
        # Create
        r = client.post(
            "/api/label-translations",
            json={"label": "Rent", "translation": "Miete"},
            headers=auth_headers,
        )
        assert r.status_code == 201
        created = r.json()
        assert created["label"] == "rent"  # stored normalized
        assert created["translation"] == "Miete"

        # List
        r = client.get("/api/label-translations", headers=auth_headers)
        assert r.status_code == 200
        assert [row["label"] for row in r.json()] == ["rent"]

        # Update
        r = client.put(
            f"/api/label-translations/{created['id']}",
            json={"translation": "Miete (kalt)"},
            headers=auth_headers,
        )
        assert r.status_code == 200
        assert r.json()["translation"] == "Miete (kalt)"

        # Delete
        r = client.delete(
            f"/api/label-translations/{created['id']}", headers=auth_headers
        )
        assert r.status_code == 204
        r = client.get("/api/label-translations", headers=auth_headers)
        assert r.json() == []

    def test_upsert_by_normalized_label(self, client, auth_headers):
        """Creating "Rent" after "rent " updates the same row instead
        of duplicating it."""
        client.post(
            "/api/label-translations",
            json={"label": "Rent", "translation": "Miete"},
            headers=auth_headers,
        )
        r = client.post(
            "/api/label-translations",
            json={"label": "  rent ", "translation": "Miete (kalt)"},
            headers=auth_headers,
        )
        assert r.status_code == 201

        rows = client.get(
            "/api/label-translations", headers=auth_headers
        ).json()
        assert len(rows) == 1
        assert rows[0]["translation"] == "Miete (kalt)"

    def test_translations_are_user_scoped(
        self, client, auth_headers, second_auth_headers
    ):
        """Rows are invisible to other users; foreign ids 404."""
        created = client.post(
            "/api/label-translations",
            json={"label": "Rent", "translation": "Miete"},
            headers=auth_headers,
        ).json()

        # Another user sees an empty list…
        other = client.get("/api/label-translations", headers=second_auth_headers)
        assert other.json() == []

        # …and cannot touch the row.
        r = client.put(
            f"/api/label-translations/{created['id']}",
            json={"translation": "Hacked"},
            headers=second_auth_headers,
        )
        assert r.status_code == 404
        r = client.delete(
            f"/api/label-translations/{created['id']}",
            headers=second_auth_headers,
        )
        assert r.status_code == 404

    def test_requires_auth(self, client):
        r = client.get("/api/label-translations")
        assert r.status_code == 401


class TestGermanExportTranslatesLabels:
    """The German export translates hand-entered labels; the English
    export shows the stored (English) names as-is."""

    def _labels(self, wb):
        ws = wb["BUDGET"]
        labels = set()
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str):
                    labels.add(cell.value)
        return labels

    def test_german_export_translates_known_labels(
        self, client, auth_headers, db_session
    ):
        bid = _create_budget_with_income_and_items(client, auth_headers)

        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(
            BytesIO(
                build_budget_excel(
                    budget, db_session, include_chart_sheet=False, lang="de"
                )
            )
        )

        labels = self._labels(wb)
        # Built-in dictionary applies…
        assert "Miete" in labels
        assert "Gehalt" in labels
        assert "Wohnen" in labels
        # …untranslatable brand names pass through…
        assert "CsFloat" in labels
        # …and the English stored names are gone.
        assert "Rent" not in labels
        assert "Salary" not in labels
        assert "Housing" not in labels

    def test_english_export_keeps_stored_labels(
        self, client, auth_headers, db_session
    ):
        bid = _create_budget_with_income_and_items(client, auth_headers)

        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(
            BytesIO(
                build_budget_excel(
                    budget, db_session, include_chart_sheet=False, lang="en"
                )
            )
        )

        labels = self._labels(wb)
        assert "Rent" in labels
        assert "Salary" in labels
        assert "Miete" not in labels

    def test_user_override_wins_over_builtin(
        self, client, auth_headers, db_session
    ):
        bid = _create_budget_with_income_and_items(client, auth_headers)
        client.post(
            "/api/label-translations",
            json={"label": "Rent", "translation": "Meine Miete"},
            headers=auth_headers,
        )

        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(
            BytesIO(
                build_budget_excel(
                    budget, db_session, include_chart_sheet=False, lang="de"
                )
            )
        )

        labels = self._labels(wb)
        assert "Meine Miete" in labels
        assert "Miete" not in labels


class TestUsedLabels:
    """GET /api/label-translations/used-labels — every distinct label
    the user has entered, with its current display translation."""

    def test_lists_labels_across_budgets(self, client, auth_headers):
        # Two budgets sharing one label ("Rent" twice), plus a
        # translatable, an untranslated, and an income label.
        for title, month in (("July 2026", 7), ("August 2026", 8)):
            bid = client.post(
                "/api/budgets/",
                json={"title": title, "month": month, "year": 2026},
                headers=auth_headers,
            ).json()["id"]
            client.post(
                f"/api/budgets/{bid}/income",
                json={"label": "Salary", "projected_amount": 1, "actual_amount": 1},
                headers=auth_headers,
            )
            cat = client.post(
                f"/api/budgets/{bid}/categories",
                json={"name": "Housing", "sort_order": 0},
                headers=auth_headers,
            ).json()
            client.post(
                f"/api/categories/{cat['id']}/items",
                json={"label": "Rent", "projected_cost": 1, "actual_cost": 1},
                headers=auth_headers,
            )
        # One budget additionally carries the untranslatable brand name.
        bid = client.post(
            "/api/budgets/",
            json={"title": "September 2026", "month": 9, "year": 2026},
            headers=auth_headers,
        ).json()["id"]
        cat = client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "Housing", "sort_order": 0},
            headers=auth_headers,
        ).json()
        client.post(
            f"/api/categories/{cat['id']}/items",
            json={"label": "CsFloat", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )

        rows = client.get(
            "/api/label-translations/used-labels", headers=auth_headers
        ).json()
        by_label = {row["label"]: row for row in rows}
        assert set(by_label) == {"Rent", "CsFloat", "Salary"}

        # "Rent" was used in both budgets; the built-in dictionary
        # supplies its display name.
        rent = by_label["Rent"]
        assert rent["occurrences"] == 2
        assert rent["kinds"] == ["item"]
        assert rent["translation"] == "Miete"
        assert rent["source"] == "builtin"

        # Brand names pass through untranslated.
        assert by_label["CsFloat"]["translation"] is None
        assert by_label["CsFloat"]["source"] is None

        # Income rows are tagged so the editor can badge them.
        salary = by_label["Salary"]
        assert salary["kinds"] == ["income"]
        assert salary["translation"] == "Gehalt"

    def test_user_translation_shadows_builtin(self, client, auth_headers):
        bid = client.post(
            "/api/budgets/",
            json={"title": "July 2026", "month": 7, "year": 2026},
            headers=auth_headers,
        ).json()["id"]
        cat = client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "Housing", "sort_order": 0},
            headers=auth_headers,
        ).json()
        client.post(
            f"/api/categories/{cat['id']}/items",
            json={"label": "Rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )
        client.post(
            "/api/label-translations",
            json={"label": "Rent", "translation": "Meine Miete"},
            headers=auth_headers,
        )

        rows = client.get(
            "/api/label-translations/used-labels", headers=auth_headers
        ).json()
        assert rows[0]["translation"] == "Meine Miete"
        assert rows[0]["source"] == "user"

    def test_labels_are_user_scoped(self, client, auth_headers, second_auth_headers):
        bid = client.post(
            "/api/budgets/",
            json={"title": "July 2026", "month": 7, "year": 2026},
            headers=auth_headers,
        ).json()["id"]
        cat = client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "Housing", "sort_order": 0},
            headers=auth_headers,
        ).json()
        client.post(
            f"/api/categories/{cat['id']}/items",
            json={"label": "Rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )

        other = client.get(
            "/api/label-translations/used-labels", headers=second_auth_headers
        )
        assert other.json() == []


class TestRenameLabel:
    """POST /api/label-translations/rename-label — rename a stored
    label everywhere it appears (items + income, across budgets)."""

    def _create_budget(self, client, auth_headers, title, month):
        bid = client.post(
            "/api/budgets/",
            json={"title": title, "month": month, "year": 2026},
            headers=auth_headers,
        ).json()["id"]
        cat = client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "Housing", "sort_order": 0},
            headers=auth_headers,
        ).json()
        return bid, cat["id"]

    def test_renames_items_and_income_across_budgets(
        self, client, auth_headers
    ):
        bid1, cat1 = self._create_budget(client, auth_headers, "July 2026", 7)
        bid2, cat2 = self._create_budget(client, auth_headers, "August 2026", 8)

        # Same label, different stored casing — both are one label.
        client.post(
            f"/api/categories/{cat1}/items",
            json={"label": "rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )
        client.post(
            f"/api/categories/{cat2}/items",
            json={"label": "Rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )
        client.post(
            f"/api/budgets/{bid2}/income",
            json={"label": "rent", "projected_amount": 5, "actual_amount": 5},
            headers=auth_headers,
        )
        client.post(
            f"/api/budgets/{bid2}/income",
            json={"label": "Extra", "projected_amount": 5, "actual_amount": 5},
            headers=auth_headers,
        )

        r = client.post(
            "/api/label-translations/rename-label",
            json={"label": "rent", "new_label": "Rent (cold)"},
            headers=auth_headers,
        )
        assert r.status_code == 200
        assert r.json() == {"items": 2, "incomes": 1}

        for bid in (bid1, bid2):
            imported = client.get(
                f"/api/budgets/{bid}", headers=auth_headers
            ).json()
            for cat in imported["categories"]:
                assert {i["label"] for i in cat["items"]} == {"Rent (cold)"}
        imported2 = client.get(f"/api/budgets/{bid2}", headers=auth_headers).json()
        assert {i["label"] for i in imported2["incomes"]} == {
            "Rent (cold)",
            "Extra",
        }

    def test_case_only_fix_is_allowed(self, client, auth_headers):
        """"rent" → "Rent" — same normalized label, no conflict."""
        bid, cat = self._create_budget(client, auth_headers, "July 2026", 7)
        client.post(
            f"/api/categories/{cat}/items",
            json={"label": "rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )

        r = client.post(
            "/api/label-translations/rename-label",
            json={"label": "rent", "new_label": "Rent"},
            headers=auth_headers,
        )
        assert r.status_code == 200
        assert r.json() == {"items": 1, "incomes": 0}

        imported = client.get(f"/api/budgets/{bid}", headers=auth_headers).json()
        assert imported["categories"][0]["items"][0]["label"] == "Rent"

    def test_rename_to_existing_label_is_rejected(
        self, client, auth_headers
    ):
        """Merging two labels is a manual decision — 409, nothing changes."""
        bid, cat = self._create_budget(client, auth_headers, "July 2026", 7)
        client.post(
            f"/api/categories/{cat}/items",
            json={"label": "Rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )
        client.post(
            f"/api/categories/{cat}/items",
            json={"label": "Cold rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )

        r = client.post(
            "/api/label-translations/rename-label",
            json={"label": "Cold rent", "new_label": "Rent"},
            headers=auth_headers,
        )
        assert r.status_code == 409

        imported = client.get(f"/api/budgets/{bid}", headers=auth_headers).json()
        labels = {i["label"] for i in imported["categories"][0]["items"]}
        assert labels == {"Rent", "Cold rent"}

    def test_unknown_label_404(self, client, auth_headers):
        self._create_budget(client, auth_headers, "July 2026", 7)
        r = client.post(
            "/api/label-translations/rename-label",
            json={"label": "Nonexistent", "new_label": "Whatever"},
            headers=auth_headers,
        )
        assert r.status_code == 404

    def test_translation_row_follows_the_rename(self, client, auth_headers):
        """A display-translation row is remapped to the new label; an
        identity row is dropped (the dictionary covers it)."""
        bid, cat = self._create_budget(client, auth_headers, "July 2026", 7)
        client.post(
            f"/api/categories/{cat}/items",
            json={"label": "rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )
        client.post(
            "/api/label-translations",
            json={"label": "rent", "translation": "Kaltmiete"},
            headers=auth_headers,
        )

        client.post(
            "/api/label-translations/rename-label",
            json={"label": "rent", "new_label": "Rent (cold)"},
            headers=auth_headers,
        )

        rows = client.get("/api/label-translations", headers=auth_headers).json()
        assert [(row["label"], row["translation"]) for row in rows] == [
            ("rent (cold)", "Kaltmiete")
        ]

        # …and the German display follows in used-labels.
        used = client.get(
            "/api/label-translations/used-labels", headers=auth_headers
        ).json()
        assert used[0]["label"] == "Rent (cold)"
        assert used[0]["translation"] == "Kaltmiete"
        assert used[0]["source"] == "user"

    def test_scoped_to_current_user(self, client, auth_headers, second_auth_headers):
        bid, cat = self._create_budget(client, auth_headers, "July 2026", 7)
        client.post(
            f"/api/categories/{cat}/items",
            json={"label": "rent", "projected_cost": 1, "actual_cost": 1},
            headers=auth_headers,
        )

        r = client.post(
            "/api/label-translations/rename-label",
            json={"label": "rent", "new_label": "Renamed by attacker"},
            headers=second_auth_headers,
        )
        assert r.status_code == 404

        imported = client.get(f"/api/budgets/{bid}", headers=auth_headers).json()
        assert imported["categories"][0]["items"][0]["label"] == "rent"

