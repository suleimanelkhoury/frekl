"""Tests for the Excel export endpoint — GET /api/budgets/{id}/export.

The exported file must be in the same template format the import parser
understands, so an exported budget can be re-imported losslessly.
"""

from io import BytesIO

from openpyxl import load_workbook

from app.services.excel_export import build_budget_excel
from tests.conftest import requires_soffice


def _create_budget_with_data(client, auth_headers):
    """Create a budget with income, categories, and items via the API.

    Stored names are English-canonical ("Salary", "Housing", "Rent"…).
    Returns the budget_id.
    """
    resp = client.post(
        "/api/budgets/",
        json={"month": 7, "year": 2026},
        headers=auth_headers,
    )
    bid = resp.json()["id"]

    client.post(
        f"/api/budgets/{bid}/income",
        json={
            "label": "Salary",
            "projected_amount": "2500",
            "actual_amount": "2600",
        },
        headers=auth_headers,
    )
    client.post(
        f"/api/budgets/{bid}/income",
        json={
            "label": "Extra",
            "projected_amount": "300",
            "actual_amount": "450",
        },
        headers=auth_headers,
    )

    r = client.post(
        f"/api/budgets/{bid}/categories",
        json={"name": "Housing", "sort_order": 0},
        headers=auth_headers,
    )
    cat1 = r.json()["id"]
    r = client.post(
        f"/api/budgets/{bid}/categories",
        json={"name": "Transportation", "sort_order": 1},
        headers=auth_headers,
    )
    cat2 = r.json()["id"]

    client.post(
        f"/api/categories/{cat1}/items",
        json={"label": "Rent", "projected_cost": "900", "actual_cost": "850"},
        headers=auth_headers,
    )
    client.post(
        f"/api/categories/{cat1}/items",
        json={"label": "Electricity", "projected_cost": "80", "actual_cost": "75"},
        headers=auth_headers,
    )
    client.post(
        f"/api/categories/{cat2}/items",
        json={"label": "Fuel", "projected_cost": "150", "actual_cost": "165"},
        headers=auth_headers,
    )

    return bid


class TestExcelExport:
    """Tests for GET /api/budgets/{id}/export."""

    def test_export_returns_xlsx(self, client, auth_headers):
        """Export returns a downloadable .xlsx with the right content type."""
        bid = _create_budget_with_data(client, auth_headers)

        response = client.get(f"/api/budgets/{bid}/export", headers=auth_headers)

        assert response.status_code == 200
        assert (
            response.headers["content-type"]
            == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        assert "attachment" in response.headers.get("content-disposition", "").lower()
        # Bytes must be a valid .xlsx (zip) file
        assert response.content[:2] == b"PK"

        wb = load_workbook(BytesIO(response.content))
        assert "BUDGET" in wb.sheetnames

    def test_export_language_follows_accept_language(self, client, auth_headers):
        """The export's fixed labels follow the UI language.

        "de" → German labels, anything else → English (the app's
        fallback, mirroring the bilingual error texts). Stored names
        are English-canonical: the English export shows them as-is,
        the German export translates the known ones.
        """
        bid = _create_budget_with_data(client, auth_headers)

        de = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "de"},
        )
        en = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "en"},
        )
        default = client.get(f"/api/budgets/{bid}/export", headers=auth_headers)

        de_ws = load_workbook(BytesIO(de.content))["BUDGET"]
        en_ws = load_workbook(BytesIO(en.content))["BUDGET"]
        default_ws = load_workbook(BytesIO(default.content))["BUDGET"]

        # German when requested…
        assert de_ws["B2"].value == "JULI 2026 BUDGET"
        assert de_ws["B4"].value == "SOLL MONATLICHES EINKOMMEN"
        assert de_ws["B15"].value == "Zwischensumme"
        assert de_ws["G20"].value == "SOLL GESAMTKOSTEN"
        # …English otherwise (explicit header and the no-header fallback).
        assert en_ws["B2"].value == "JULY 2026 BUDGET"
        assert en_ws["B4"].value == "PROJECTED MONTHLY INCOME"
        assert en_ws["B15"].value == "Subtotal"
        assert en_ws["G20"].value == "TOTAL PROJECTED COSTS"
        assert default_ws["B4"].value == "PROJECTED MONTHLY INCOME"
        # Known categories translate in the German export ("Housing" →
        # "Wohnen") and pass through in the English export; both use
        # Title Case.
        assert de_ws["B12"].value == "Wohnen"
        assert en_ws["B12"].value == "Housing"
        # User data — income labels — translates in the German export
        # too ("Salary" → "Gehalt").
        assert de_ws["C4"].value == "Gehalt"
        assert en_ws["C4"].value == "Salary"

    def test_export_english_roundtrip_reimport(
        self, client, auth_headers, second_auth_headers
    ):
        """An English export re-imports to the same data.

        The English export shows the stored (English-canonical) names
        as-is, so the re-import stores exactly the source labels. The
        importer tolerates every label language the exporter writes
        (its skip/subtotal sets are derived from the same label table),
        and the English month title parses to the right month.
        """
        bid = _create_budget_with_data(client, auth_headers)

        exported = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "en"},
        )
        assert exported.status_code == 200

        reimport = client.post(
            "/api/budgets/import",
            files={
                "file": (
                    "exported.xlsx",
                    exported.content,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=second_auth_headers,
        )
        assert reimport.status_code == 201
        new_bid = reimport.json()["budget_id"]

        imported = client.get(
            f"/api/budgets/{new_bid}", headers=second_auth_headers
        ).json()

        # English title parsed to the same month/year.
        assert imported["month"] == 7
        assert imported["year"] == 2026

        # Same content as the source budget — the English export shows
        # the stored names as-is, so the re-import keeps them.
        assert len(imported["incomes"]) == 2
        income_by_label = {i["label"]: i for i in imported["incomes"]}
        assert income_by_label["Salary"]["projected_amount"] == "2500.00"
        assert income_by_label["Salary"]["actual_amount"] == "2600.00"
        assert income_by_label["Extra"]["projected_amount"] == "300.00"
        cats_by_name = {c["name"]: c for c in imported["categories"]}
        assert set(cats_by_name) == {"Housing", "Transportation"}
        housing_items = {i["label"]: i for i in cats_by_name["Housing"]["items"]}
        assert housing_items["Rent"]["projected_cost"] == "900.00"
        assert housing_items["Rent"]["actual_cost"] == "850.00"
        assert housing_items["Electricity"]["projected_cost"] == "80.00"

    def test_export_roundtrip_reimport(self, client, auth_headers, second_auth_headers):
        """Exporting a budget then re-importing it preserves all data.

        The German export translates the English-canonical stored names
        ("Salary" → "Gehalt", "Housing" → "Wohnen", "Rent" → "Miete");
        the importer stores what the file says, so the re-import keeps
        the German display names. Importing the export as a *different*
        user proves the file round-trips without tripping the per-user
        duplicate detector.
        """
        bid = _create_budget_with_data(client, auth_headers)

        # Pin the German export: without an Accept-Language header the
        # endpoint falls back to English (the app's fallback language).
        exported = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "de"},
        )
        assert exported.status_code == 200

        # Re-import the exported file as a second user — the duplicate
        # detector is scoped per-user, so this must succeed.
        reimport = client.post(
            "/api/budgets/import",
            files={
                "file": (
                    "exported.xlsx",
                    exported.content,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=second_auth_headers,
        )
        assert reimport.status_code == 201
        new_bid = reimport.json()["budget_id"]

        imported = client.get(
            f"/api/budgets/{new_bid}", headers=second_auth_headers
        ).json()

        # The exported file re-imports with the same content as the source
        # (the exported title is UPPERCASED like the template's B2 cell;
        # only its month/year are stored — there is no budget title)
        assert imported["month"] == 7
        assert imported["year"] == 2026

        # Income preserved (labels translated to German + amounts)
        assert len(imported["incomes"]) == 2
        income_by_label = {i["label"]: i for i in imported["incomes"]}
        assert income_by_label["Gehalt"]["projected_amount"] == "2500.00"
        assert income_by_label["Gehalt"]["actual_amount"] == "2600.00"
        assert income_by_label["Extra"]["projected_amount"] == "300.00"
        assert income_by_label["Extra"]["actual_amount"] == "450.00"

        # Categories preserved (names + items + amounts)
        assert len(imported["categories"]) == 2
        cats_by_name = {c["name"]: c for c in imported["categories"]}
        assert set(cats_by_name) == {"Wohnen", "Transport"}

        wohnen_items = {i["label"]: i for i in cats_by_name["Wohnen"]["items"]}
        assert len(wohnen_items) == 2
        assert wohnen_items["Miete"]["projected_cost"] == "900.00"
        assert wohnen_items["Miete"]["actual_cost"] == "850.00"
        assert wohnen_items["Strom"]["projected_cost"] == "80.00"
        assert wohnen_items["Strom"]["actual_cost"] == "75.00"

        transport_items = {i["label"]: i for i in cats_by_name["Transport"]["items"]}
        assert len(transport_items) == 1
        assert transport_items["Benzin"]["projected_cost"] == "150.00"
        assert transport_items["Benzin"]["actual_cost"] == "165.00"

    def test_export_duplicate_reimport_rejected(self, client, auth_headers):
        """Re-importing an export while the original exists returns 409.

        This is the strongest round-trip signal: when the source budget was
        itself created from an export (so its title already matches the
        "<Month> <Year> BUDGET" template), the re-export reproduces it so
        faithfully that the duplicate detector flags the re-import.
        """
        # Create the source budget by importing a constructed file with the
        # same title the export would produce, so fingerprints line up.
        from io import BytesIO

        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "Juli 2026 BUDGET"
        ws.append(["Label", "SOLL", "IST"])
        ws.append(["Einkommen", 2500, 2600])
        ws.append(["Wohnen", "", ""])
        ws.append(["Miete", 900, 850])

        buf = BytesIO()
        wb.save(buf)

        # Import the template-style file first
        import_resp = client.post(
            "/api/budgets/import",
            files={
                "file": (
                    "source.xlsx",
                    buf.getvalue(),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=auth_headers,
        )
        assert import_resp.status_code == 201
        bid = import_resp.json()["budget_id"]

        # Export it (German, so the title matches the source fingerprint)
        # and re-import the export as the SAME user → duplicate 409.
        exported = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "de"},
        )
        assert exported.status_code == 200

        reimport = client.post(
            "/api/budgets/import",
            files={
                "file": (
                    "exported.xlsx",
                    exported.content,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=auth_headers,
        )
        assert reimport.status_code == 409

    def test_export_unauthorized(self, client):
        """Exporting without auth returns 401."""
        response = client.get("/api/budgets/1/export")
        assert response.status_code == 401

    def test_export_exposes_content_disposition_via_cors(self, client, auth_headers):
        """CORS exposes Content-Disposition so the frontend can read the
        download filename (budget-<title>.<ext>).

        Without Access-Control-Expose-Headers the browser hides the
        header from cross-origin JS and the download falls back to
        "budget-<id>".
        """
        bid = _create_budget_with_data(client, auth_headers)

        response = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Origin": "http://localhost:5173"},
        )

        assert response.status_code == 200
        exposed = response.headers.get("access-control-expose-headers", "")
        assert "content-disposition" in exposed.lower()

    def test_export_nonexistent(self, client, auth_headers):
        """Exporting a budget that doesn't exist returns 404."""
        response = client.get("/api/budgets/99999/export", headers=auth_headers)
        assert response.status_code == 404

    def test_export_other_users_budget(self, client, auth_headers, second_auth_headers):
        """A user cannot export another user's budget."""
        bid = _create_budget_with_data(client, auth_headers)
        response = client.get(f"/api/budgets/{bid}/export", headers=second_auth_headers)
        assert response.status_code == 403


class TestBuildBudgetExcel:
    """Unit tests for the excel building service (no HTTP)."""

    def test_excel_has_expected_structure(self, client, auth_headers, db_session):
        """The built worksheet has the template structure (B2 title, blocks)."""
        bid = _create_budget_with_data(client, auth_headers)

        # Build an in-memory Budget model instance against the test DB so the
        # service can load its relationships via selectinload.
        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        xlsx = build_budget_excel(budget, db_session)

        wb = load_workbook(BytesIO(xlsx))
        ws = wb["BUDGET"]

        # Title in B2 (UPPERCASE month like the template)
        assert ws["B2"].value == "JULI 2026 BUDGET"

        # Income section headers
        assert ws["B4"].value == "SOLL MONATLICHES EINKOMMEN"
        assert ws["B8"].value == "IST MONATLICHES EINKOMMEN"

        # Income labels in column C with values in column E (the
        # German export translates the stored "Salary" → "Gehalt")
        col_c = [ws.cell(row=r, column=3).value for r in range(1, ws.max_row + 1)]
        assert "Gehalt" in col_c
        assert "Extra" in col_c

        # Balance labels present (right block, column G)
        col_g = [ws.cell(row=r, column=7).value for r in range(1, ws.max_row + 1)]
        balance_texts = " ".join(str(v) for v in col_g if v)
        assert "SOLL BALANCE" in balance_texts
        assert "IST BALANCE" in balance_texts
        assert "UNTERSCHIED" in balance_texts

        # Category headers present in Title Case (first letter big)
        col_b = [ws.cell(row=r, column=2).value for r in range(1, ws.max_row + 1)]
        headerless_b = [v for v in col_b if v and v != "Zwischensumme"]
        # Categories are distributed across the two blocks; both headers must
        # appear somewhere.
        assert ("Wohnen" in headerless_b) or ("Wohnen" in col_g)
        assert ("Transport" in headerless_b) or ("Transport" in col_g)

        # Item labels present (preserve their original case)
        item_labels = [
            v
            for v in col_b + col_g
            if v
            and v not in ("Zwischensumme", "Wohnen", "Transport")
            and not str(v).startswith(("SOLL ", "IST ", "GESAMT", "UNTERSCHIED"))
        ]
        assert "Miete" in item_labels
        assert "Strom" in item_labels
        assert "Benzin" in item_labels

        # "Zwischensumme" subtotal rows exist
        assert any(v == "Zwischensumme" for v in col_b + col_g if v)

        # Totals section present
        totals_texts = " ".join(str(v) for v in col_g if v)
        assert "SOLL GESAMTKOSTEN" in totals_texts
        assert "IST GESAMTKOSTEN" in totals_texts
        assert "GESAMTUNTERSCHIED" in totals_texts

    def test_excel_separator_row_between_categories(
        self, client, auth_headers, db_session
    ):
        """Consecutive categories in one block get a blank row between them."""
        bid = _create_budget_with_data(client, auth_headers)
        from app.models.budget import Budget

        # Add a third category (Versicherung, 1 item). With three small
        # categories the blocks pack left-to-right: everything fits in
        # the left block, so all tables stack in column B.
        r = client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "Versicherung", "sort_order": 2},
            headers=auth_headers,
        )
        cat3 = r.json()["id"]
        client.post(
            f"/api/categories/{cat3}/items",
            json={"label": "Hausrat", "projected_cost": "10", "actual_cost": "10"},
            headers=auth_headers,
        )

        budget = db_session.get(Budget, bid)
        xlsx = build_budget_excel(budget, db_session)

        wb = load_workbook(BytesIO(xlsx))
        ws = wb["BUDGET"]

        # Left block: Wohnen rows 12-15 (header 12, Miete 13, Strom 14,
        # Zwischensumme 15), blank row 16, Transport 17-19, blank 20,
        # Versicherung 21-23.
        assert ws["B16"].value is None  # the separator row
        assert ws["B17"].value == "Transport"
        assert ws["B18"].value == "Benzin"
        assert ws["B19"].value == "Zwischensumme"
        assert ws["B21"].value == "Versicherung"
        assert ws["B22"].value == "Hausrat"
        assert ws["B23"].value == "Zwischensumme"

        # Left block holds everything: last_cat_row = 23, totals at
        # 24/26/28, and the grand total sums only the left subtotals.
        assert ws["G24"].value == "SOLL GESAMTKOSTEN"
        assert str(ws["J24"].value) == "=SUM(C15,C19,C23)"

    def test_excel_per_row_and_subtotal_difference(
        self, client, auth_headers, db_session
    ):
        """Every item row has its own Unterschied formula; Zwischensumme too."""
        bid = _create_budget_with_data(client, auth_headers)
        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        xlsx = build_budget_excel(budget, db_session)

        wb = load_workbook(BytesIO(xlsx))
        ws = wb["BUDGET"]

        # Wohnen (left block, columns B/C/D/E) starts at row 12
        # Miete at row 13, Strom at 14, Zwischensumme at 15
        assert ws["B13"].value == "Miete"
        assert ws["C13"].value == 900
        assert ws["D13"].value == 850
        assert ws["E13"].value == "=C13-D13"  # per-row difference
        assert ws["E14"].value == "=C14-D14"  # per-row difference

        # Zwischensumme subtotal with SUM formulas + difference
        assert ws["B15"].value == "Zwischensumme"
        assert ws["C15"].value == "=SUM(C13:C14)"
        assert ws["D15"].value == "=SUM(D13:D14)"
        assert ws["E15"].value == "=C15-D15"

    def test_excel_income_balance_and_totals_formulas(
        self, client, auth_headers, db_session
    ):
        """The balance + totals rows reference each other like the template."""
        bid = _create_budget_with_data(client, auth_headers)
        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        xlsx = build_budget_excel(budget, db_session)

        wb = load_workbook(BytesIO(xlsx))
        ws = wb["BUDGET"]

        # Income values: SOLL at E4/E5, IST at E8/E9 (IST block mirrors
        # the SOLL block one blank row below).
        assert ws["E4"].value == 2500.0
        assert ws["E5"].value == 300.0
        assert ws["E8"].value == 2600.0
        assert ws["E9"].value == 450.0

        # Two small categories pack into the left block: Wohnen rows
        # 12-15 (Zwischensumme 15), blank 16, Transport 17-19
        # (Zwischensumme 19) → last_cat_row = 19, totals at 20/22/24.
        assert ws["G20"].value == "SOLL GESAMTKOSTEN"
        assert ws["G22"].value == "IST GESAMTKOSTEN"
        assert ws["G24"].value == "GESAMTUNTERSCHIED"
        # Subtotal-cell references (Wohnen subtotal C15, Transport C19)
        assert str(ws["J20"].value) == "=SUM(C15,C19)"
        assert str(ws["J22"].value) == "=SUM(D15,D19)"
        assert str(ws["J24"].value) == "=J20-J22"

    def test_excel_chart_sheet_and_recalc_flags(self, client, auth_headers, db_session):
        """include_chart_sheet controls the DIAGRAMME sheet; recalc stays on.

        The PDF export builds the workbook without the cosmetic DIAGRAMME
        sheet. openpyxl always writes ``fullCalcOnLoad="1"`` (it stores
        formulas without cached results), so the export's sums display
        in every viewer and get computed before the PDF conversion.
        """
        bid = _create_budget_with_data(client, auth_headers)
        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)

        default = load_workbook(BytesIO(build_budget_excel(budget, db_session)))
        assert default.sheetnames == ["BUDGET", "DIAGRAMME"]
        assert default.calculation.fullCalcOnLoad is True

        pdf_variant = load_workbook(
            BytesIO(build_budget_excel(budget, db_session, include_chart_sheet=False))
        )
        assert pdf_variant.sheetnames == ["BUDGET"]
        assert pdf_variant.calculation.fullCalcOnLoad is True

    def test_excel_income_rows_written_as_is(self, client, auth_headers, db_session):
        """Income rows are written with their real labels — no duplication.

        Budgets whose incomes are not labeled "Einkommen" (e.g. Gehalt,
        Extra) used to get their first income duplicated into both
        template rows (and the second income dropped), corrupting the
        displayed income total. The importer now anchors on any known
        income label, so the real rows round-trip.
        """
        resp = client.post(
            "/api/budgets/",
            json={"month": 5, "year": 2026},
            headers=auth_headers,
        )
        bid = resp.json()["id"]
        client.post(
            f"/api/budgets/{bid}/income",
            json={
                "label": "Gehalt",
                "projected_amount": "3200",
                "actual_amount": "3245.50",
            },
            headers=auth_headers,
        )
        client.post(
            f"/api/budgets/{bid}/income",
            json={
                "label": "Extra",
                "projected_amount": "250",
                "actual_amount": "180",
            },
            headers=auth_headers,
        )

        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(BytesIO(build_budget_excel(budget, db_session)))
        ws = wb["BUDGET"]

        # Real labels and amounts, each exactly once per block
        assert ws["C4"].value == "Gehalt"
        assert ws["C5"].value == "Extra"
        assert ws["E4"].value == 3200.0
        assert ws["E5"].value == 250.0
        assert ws["C8"].value == "Gehalt"
        assert ws["C9"].value == "Extra"
        assert ws["E8"].value == 3245.5
        assert ws["E9"].value == 180.0

    @requires_soffice
    def test_excel_evaluated_totals_match_subtotals(
        self, client, auth_headers, db_session, tmp_path
    ):
        """LibreOffice-evaluated grand totals equal the category subtotals.

        Regression test for the doubled totals: the SOLL/IST GESAMTKOSTEN
        formulas sum only the per-category Zwischensumme cells, so the
        values a spreadsheet app computes must equal the sum of the
        category subtotals (and the balance boxes must reflect them).
        Needs the soffice binary — see ``requires_soffice``.
        """
        import subprocess

        bid = _create_budget_with_data(client, auth_headers)
        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        xlsx = build_budget_excel(budget, db_session)

        source = tmp_path / "check.xlsx"
        source.write_bytes(xlsx)
        subprocess.run(
            [
                "soffice",
                "--headless",
                "--norestore",
                "--nologo",
                f"-env:UserInstallation=file://{tmp_path / 'lo-profile'}",
                "--convert-to",
                "csv",
                "--outdir",
                str(tmp_path),
                str(source),
            ],
            check=True,
            capture_output=True,
            timeout=120,
        )

        import csv

        with open(tmp_path / "check.csv", newline="") as fh:
            rows = list(csv.reader(fh))

        # Income: Einkommen 2500/2600 + Extra 300/450. Categories:
        # Wohnen 980/925, Transport 150/165.
        assert _csv_value(rows, "SOLL GESAMTKOSTEN") == 1130.0  # 980 + 150
        assert _csv_value(rows, "IST GESAMTKOSTEN") == 1090.0  # 925 + 165
        # Balance = income total - expenses total
        assert _csv_value(rows, "SOLL BALANCE") == 1670.0  # 2800 - 1130
        assert _csv_value(rows, "IST BALANCE") == 1960.0  # 3050 - 1090
        assert _csv_value(rows, "UNTERSCHIED") == 290.0  # 1960 - 1670

    def test_excel_hides_empty_categories(self, client, auth_headers, db_session):
        """Categories without items are not exported.

        A dash-only table (header + "Zwischensumme") adds nothing to the
        document, so categories without items are skipped. The JSON
        backup remains the lossless full-structure path.
        """
        bid = _create_budget_with_data(client, auth_headers)
        # Add an empty category between the two existing ones.
        client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "Versicherung", "sort_order": 1},
            headers=auth_headers,
        )

        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(BytesIO(build_budget_excel(budget, db_session)))
        ws = wb["BUDGET"]

        values = {
            str(cell.value)
            for row in ws.iter_rows()
            for cell in row
            if cell.value is not None
        }
        assert "Versicherung" not in values
        # The categories with items are still there, packed into the
        # left block (small budget → right block stays empty).
        assert "Wohnen" in values
        assert "Transport" in values

    def test_excel_blocks_pack_left_to_right(self, client, auth_headers, db_session):
        """Blocks fill left-to-right in display order, not alternating.

        The left block takes categories until it holds about half the
        total row height; only then does the right block start.
        """
        bid = _create_budget_with_data(client, auth_headers)
        # Two more categories: Versicherung with 8 and Freizeit with 9
        # items → counts [4, 3, 10, 11], total 32 rows (incl. 3
        # separators) > LEFT_ONLY_MAX_ROWS → the left block takes the
        # first three (17 + 2 separator rows ≥ half), the right block
        # starts with Freizeit.
        for name, items in (("Versicherung", 8), ("Freizeit", 9)):
            r = client.post(
                f"/api/budgets/{bid}/categories",
                json={"name": name, "sort_order": 2 if name == "Versicherung" else 3},
                headers=auth_headers,
            )
            cat_id = r.json()["id"]
            for i in range(items):
                client.post(
                    f"/api/categories/{cat_id}/items",
                    json={
                        "label": f"{name} Post {i}",
                        "projected_cost": "10",
                        "actual_cost": "10",
                    },
                    headers=auth_headers,
                )

        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(BytesIO(build_budget_excel(budget, db_session)))
        ws = wb["BUDGET"]

        col_b = [ws.cell(row=r, column=2).value for r in range(12, ws.max_row + 1)]
        col_g = [ws.cell(row=r, column=7).value for r in range(12, ws.max_row + 1)]
        # Left block: Wohnen, Transport, Versicherung (display order).
        assert "Wohnen" in col_b
        assert "Transport" in col_b
        assert "Versicherung" in col_b
        # Right block starts only after the left reached half the height
        # and holds the remaining category, in display order.
        assert "Freizeit" in col_g
        assert "Freizeit" not in col_b
        # No alternation: Freizeit (created last) must not appear in the
        # left block, Versicherung must not appear in the right block.
        assert "Versicherung" not in col_g

    def test_export_uses_brand_table_borders(self, client, auth_headers, db_session):
        """Every table shares the brand border family.

        Income blocks, category tables, balance boxes, and totals boxes
        all use the thin brand-200 border (the unified export styling).
        """
        bid = _create_budget_with_data(client, auth_headers)
        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(BytesIO(build_budget_excel(budget, db_session)))
        ws = wb["BUDGET"]

        def is_brand_border(cell) -> bool:
            for side in (
                cell.border.left,
                cell.border.right,
                cell.border.top,
                cell.border.bottom,
            ):
                if side.style != "thin":
                    return False
                color = side.color.rgb if side.color else ""
                if not str(color).endswith("F5CDBD"):
                    return False
            return True

        # Income block (SOLL label cell + first income value cell)
        assert is_brand_border(ws["B4"])
        assert is_brand_border(ws["E4"])
        # Category table (header + first item row)
        assert is_brand_border(ws["B12"])
        assert is_brand_border(ws["C13"])
        # Balance box (label + value) and totals box
        assert is_brand_border(ws["G4"])
        assert is_brand_border(ws["J4"])
        assert is_brand_border(ws["G20"])
        assert is_brand_border(ws["J20"])

    def test_excel_english_labels(self, client, auth_headers, db_session):
        """lang='en' swaps every fixed label for its English counterpart.

        The service default stays German (all other tests rely on it);
        the API layer picks the language from Accept-Language.
        """
        bid = _create_budget_with_data(client, auth_headers)
        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(BytesIO(build_budget_excel(budget, db_session, lang="en")))
        ws = wb["BUDGET"]

        # Title with the English month name
        assert ws["B2"].value == "JULY 2026 BUDGET"
        # Income blocks: headers + merged monthly-income total
        assert ws["B4"].value == "PROJECTED MONTHLY INCOME"
        assert ws["B8"].value == "ACTUAL MONTHLY INCOME"
        assert ws["C6"].value == "Total Monthly Income"
        assert ws["C10"].value == "Total Monthly Income"
        # Balance boxes (with the subtitle line)
        assert ws["G4"].value == "PROJECTED BALANCE \n(Projected income minus expenses)"
        assert ws["G6"].value == "ACTUAL BALANCE \n(Actual income minus expenses)"
        assert ws["G8"].value == "DIFFERENCE \n(Actual minus projected)"
        # Category table: translated name (Wohnen → Housing), Title
        # Case sub-headers and subtotal row
        assert ws["B12"].value == "Housing"
        assert ws["C12"].value == "Estimated Cost"
        assert ws["D12"].value == "Actual Cost"
        assert ws["E12"].value == "Difference"
        assert ws["B15"].value == "Subtotal"
        # Totals
        assert ws["G20"].value == "TOTAL PROJECTED COSTS"
        assert ws["G22"].value == "TOTAL ACTUAL COSTS"
        assert ws["G24"].value == "TOTAL DIFFERENCE"
        # Formulas are untouched by the language.
        assert str(ws["J20"].value) == "=SUM(C15,C19)"
        assert str(ws["J24"].value) == "=J20-J22"

    def test_excel_category_names_title_case(self, client, auth_headers, db_session):
        """Category headers use Title Case, not ALL CAPS.

        First letter big, the rest small — matching how the app stores
        and normalizes category names. Unknown user categories keep
        their name; a stored name in the wrong casing is normalized.
        """
        bid = _create_budget_with_data(client, auth_headers)
        # An unknown category stored with odd casing (as if typed that way).
        r = client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "sonderausgaben", "sort_order": 2},
            headers=auth_headers,
        )
        cat_id = r.json()["id"]
        client.post(
            f"/api/categories/{cat_id}/items",
            json={"label": "Spende", "projected_cost": "25", "actual_cost": "25"},
            headers=auth_headers,
        )

        from app.models.budget import Budget

        budget = db_session.get(Budget, bid)
        wb = load_workbook(BytesIO(build_budget_excel(budget, db_session)))
        ws = wb["BUDGET"]

        # Known categories: Title Case (no translation in German).
        assert ws["B12"].value == "Wohnen"
        assert ws["B17"].value == "Transport"
        # Unknown category: Title Case normalization, name preserved.
        assert ws["B21"].value == "Sonderausgaben"
        # Item labels keep their original case.
        assert ws["B13"].value == "Miete"
        assert ws["B22"].value == "Spende"

    def test_export_title_case_roundtrip_unknown_category(
        self, client, auth_headers, second_auth_headers
    ):
        """An unknown Title Case category re-imports with its items.

        The export no longer writes ALL CAPS, so the importer's old
        casing heuristic can't find unknown category headers — the
        structural check (sub-header trio in the SOLL column) does.
        Without it, the category's items would land under the previous
        category.
        """
        bid = _create_budget_with_data(client, auth_headers)
        r = client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "Sonderausgaben", "sort_order": 2},
            headers=auth_headers,
        )
        cat_id = r.json()["id"]
        client.post(
            f"/api/categories/{cat_id}/items",
            json={"label": "Spende", "projected_cost": "25", "actual_cost": "30"},
            headers=auth_headers,
        )

        exported = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "de"},
        )
        assert exported.status_code == 200

        reimport = client.post(
            "/api/budgets/import",
            files={
                "file": (
                    "exported.xlsx",
                    exported.content,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=second_auth_headers,
        )
        assert reimport.status_code == 201
        imported = client.get(
            f"/api/budgets/{reimport.json()['budget_id']}",
            headers=second_auth_headers,
        ).json()

        cats_by_name = {c["name"]: c for c in imported["categories"]}
        assert set(cats_by_name) == {"Wohnen", "Transport", "Sonderausgaben"}
        sonder_items = {i["label"]: i for i in cats_by_name["Sonderausgaben"]["items"]}
        assert sonder_items["Spende"]["projected_cost"] == "25.00"
        assert sonder_items["Spende"]["actual_cost"] == "30.00"
        # The other categories keep their items too.
        assert {i["label"] for i in cats_by_name["Wohnen"]["items"]} == {
            "Miete",
            "Strom",
        }


def _csv_value(rows: list[list[str]], label: str) -> float:
    """Return the evaluated numeric cell (column J) of a label row.

    The balance/totals labels are merged across G:I with their value in
    J; labels may wrap over lines, so rows come pre-parsed by csv.reader.
    """
    for fields in rows:
        if len(fields) > 9 and fields[6].startswith(label):
            return float(fields[9])
    raise AssertionError(f"label {label!r} not found in csv")


class TestExcelFormulaInjection:
    """User-supplied text is never interpreted as a formula in exports.

    openpyxl turns any string starting with "=" into a formula cell, so
    a label like ``=HYPERLINK(...)`` would execute when the exported
    workbook (or the PDF converted from it) is opened. Labels and their
    translations must be stored as literal strings.
    """

    ITEM_LABEL = '=HYPERLINK("http://evil.example","click")'

    def _create_budget_with_formula_labels(self, client, auth_headers):
        bid = client.post(
            "/api/budgets/",
            json={"month": 4, "year": 2026},
            headers=auth_headers,
        ).json()["id"]
        client.post(
            f"/api/budgets/{bid}/income",
            json={
                "label": "=1+1",
                "projected_amount": "100",
                "actual_amount": "100",
            },
            headers=auth_headers,
        )
        cat_id = client.post(
            f"/api/budgets/{bid}/categories",
            json={"name": "=2+2", "sort_order": 0},
            headers=auth_headers,
        ).json()["id"]
        client.post(
            f"/api/categories/{cat_id}/items",
            json={
                "label": self.ITEM_LABEL,
                "projected_cost": "10",
                "actual_cost": "5",
            },
            headers=auth_headers,
        )
        return bid

    def test_formula_like_labels_written_as_text(self, client, auth_headers):
        import zipfile

        bid = self._create_budget_with_formula_labels(client, auth_headers)
        exported = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "en"},
        )
        assert exported.status_code == 200

        wb = load_workbook(BytesIO(exported.content))
        ws = wb["BUDGET"]
        # Income label, category header, and item label are plain strings
        # (data_type "s"), never formulas (data_type "f").
        assert ws["C4"].value == "=1+1"
        assert ws["C4"].data_type == "s"
        assert ws["B12"].value == "=2+2"
        assert ws["B12"].data_type == "s"
        assert ws["B13"].value == self.ITEM_LABEL
        assert ws["B13"].data_type == "s"

        chart = wb["DIAGRAMME"]
        assert chart["A2"].value == "=2+2"
        assert chart["A2"].data_type == "s"
        assert chart["B2"].value == self.ITEM_LABEL
        assert chart["B2"].data_type == "s"

        # The real formulas (subtotals, differences) are still formulas.
        assert any(c.data_type == "f" for row in ws.iter_rows() for c in row)

        # Raw sheet XML: the label text sits in a string element, not in
        # a formula element.
        with zipfile.ZipFile(BytesIO(exported.content)) as archive:
            budget_xml = archive.read("xl/worksheets/sheet1.xml")
            chart_xml = archive.read("xl/worksheets/sheet2.xml")
        assert b"<f>=1+1</f>" not in budget_xml
        assert b"<f>=2+2</f>" not in budget_xml
        assert b"=HYPERLINK" in budget_xml
        assert b"<f>=2+2</f>" not in chart_xml

    def test_formula_like_translation_written_as_text(self, client, auth_headers):
        bid = _create_budget_with_data(client, auth_headers)
        # A user translation overrides the built-in "Salary" → "Gehalt".
        r = client.post(
            "/api/label-translations",
            json={"label": "Salary", "translation": "=1+1"},
            headers=auth_headers,
        )
        assert r.status_code == 201

        exported = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "de"},
        )
        assert exported.status_code == 200

        ws = load_workbook(BytesIO(exported.content))["BUDGET"]
        assert ws["C4"].value == "=1+1"
        assert ws["C4"].data_type == "s"

    def test_formula_like_category_and_item_reimport_as_text(
        self, client, auth_headers, second_auth_headers
    ):
        bid = self._create_budget_with_formula_labels(client, auth_headers)
        exported = client.get(
            f"/api/budgets/{bid}/export",
            headers={**auth_headers, "Accept-Language": "en"},
        )
        assert exported.status_code == 200

        reimport = client.post(
            "/api/budgets/import",
            files={
                "file": (
                    "exported.xlsx",
                    exported.content,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
            headers=second_auth_headers,
        )
        assert reimport.status_code == 201, reimport.text
        imported = client.get(
            f"/api/budgets/{reimport.json()['budget_id']}",
            headers=second_auth_headers,
        ).json()

        cats = {c["name"]: c for c in imported["categories"]}
        assert "=2+2" in cats
        assert cats["=2+2"]["items"][0]["label"] == self.ITEM_LABEL
