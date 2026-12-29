"""Tests for the global exception handlers' error envelope.

Covers two guarantees of the error response shape
(``{"error": {status_code, message, detail, path, method}}``):

- HTTP headers on an exception (e.g. ``WWW-Authenticate`` on a 401)
  are sent as real response headers and never stuffed into ``detail``;
- ``detail`` carries the exception's original detail (bilingual dict,
  string, or the Pydantic error list) while ``message`` is localized.
"""


class TestUnauthorizedResponses:
    """401 responses carry WWW-Authenticate and the original detail."""

    def test_missing_token_401_headers_and_envelope(self, client):
        response = client.get("/api/auth/me")
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        error = response.json()["error"]
        assert error["status_code"] == 401
        assert error["message"] == "Not authenticated"
        # The original detail — not the exception's headers dict.
        assert error["detail"] == "Not authenticated"
        assert error["path"] == "/api/auth/me"
        assert error["method"] == "GET"

    def test_invalid_token_401_headers_and_detail(self, client):
        response = client.get(
            "/api/auth/me", headers={"Authorization": "Bearer not-a-jwt"}
        )
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        error = response.json()["error"]
        assert error["message"] == "Could not validate credentials"
        assert error["detail"] == "Could not validate credentials"

    def test_login_wrong_password_401_headers_and_detail(self, client):
        creds = {"email": "handler@test.com", "password": "securepass123"}
        client.post("/api/auth/register", json=creds)
        response = client.post(
            "/api/auth/login",
            json={"email": creds["email"], "password": "wrongpassword"},
        )
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        error = response.json()["error"]
        assert error["message"] == "Incorrect email or password."
        assert error["detail"] == {
            "en": "Incorrect email or password.",
            "de": "Falsche E-Mail oder Passwort.",
        }

    def test_401_message_follows_accept_language(self, client):
        creds = {"email": "handler2@test.com", "password": "securepass123"}
        client.post("/api/auth/register", json=creds)
        response = client.post(
            "/api/auth/login",
            json={"email": creds["email"], "password": "wrongpassword"},
            headers={"Accept-Language": "de"},
        )
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        error = response.json()["error"]
        assert error["message"] == "Falsche E-Mail oder Passwort."


class TestAppExceptionResponses:
    """AppException responses keep their bilingual detail, localized message."""

    def test_conflict_preserves_detail_and_message(self, client):
        payload = {"email": "dupe@test.com", "password": "securepass123"}
        client.post("/api/auth/register", json=payload)
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 409
        error = response.json()["error"]
        assert error["message"] == "A user with this email already exists."
        assert error["detail"] == {
            "en": "A user with this email already exists.",
            "de": "Ein Benutzer mit dieser E-Mail-Adresse existiert bereits.",
        }
        assert "www-authenticate" not in response.headers


class TestValidationErrorResponse:
    """422 responses still carry the Pydantic error list in detail."""

    def test_validation_error_keeps_error_list_in_detail(self, client):
        response = client.post("/api/auth/register", json={"email": "not-an-email"})
        assert response.status_code == 422
        error = response.json()["error"]
        assert error["status_code"] == 422
        assert isinstance(error["detail"], list)
        assert error["detail"]
