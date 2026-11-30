"""Tests for authentication endpoints — register, login, /me, and the
change-password / change-email endpoints."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest

from app.core.config import settings


# ── Registration ──────────────────────────────
class TestRegister:
    """Tests for POST /api/auth/register."""

    def test_register_success(self, client):
        """A new user can register and receives a token."""
        response = client.post(
            "/api/auth/register",
            json={"email": "newuser@test.com", "password": "securepass123"},
        )
        assert response.status_code == 201
        data = response.json()
        assert data["token_type"] == "bearer"
        assert "access_token" in data
        assert data["user"]["email"] == "newuser@test.com"
        assert "password_hash" not in data["user"]
        assert "password" not in data["user"]
        assert "id" in data["user"]

    def test_register_duplicate_email(self, client):
        """Registering with an existing email returns 409."""
        payload = {"email": "dup@test.com", "password": "securepass123"}
        client.post("/api/auth/register", json=payload)

        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 409
        body = response.json()
        # AppException responses use {"error": {"message": ...}}
        message = body.get("error", {}).get("message", "")
        assert "already exists" in message.lower()

    def test_register_invalid_email(self, client):
        """An invalid email format returns a 422 validation error."""
        response = client.post(
            "/api/auth/register",
            json={"email": "not-an-email", "password": "securepass123"},
        )
        assert response.status_code == 422

    def test_register_short_password(self, client):
        """A password shorter than 8 characters returns a 422 validation error."""
        response = client.post(
            "/api/auth/register",
            json={"email": "short@test.com", "password": "short"},
        )
        assert response.status_code == 422

    def test_register_missing_fields(self, client):
        """Missing required fields return a 422 validation error."""
        response = client.post("/api/auth/register", json={"email": "a@b.com"})
        assert response.status_code == 422


# ── Login ─────────────────────────────────────
class TestLogin:
    """Tests for POST /api/auth/login."""

    @pytest.fixture()
    def registered_user(self, client):
        """Register a user that login tests can authenticate."""
        creds = {"email": "login@test.com", "password": "securepass123"}
        client.post("/api/auth/register", json=creds)
        return creds

    def test_login_success(self, client, registered_user):
        """A registered user can log in and receives a token."""
        response = client.post("/api/auth/login", json=registered_user)
        assert response.status_code == 200
        data = response.json()
        assert data["token_type"] == "bearer"
        assert "access_token" in data
        assert data["user"]["email"] == registered_user["email"]

    def test_login_wrong_password(self, client, registered_user):
        """Login with the wrong password returns 401."""
        response = client.post(
            "/api/auth/login",
            json={"email": registered_user["email"], "password": "wrongpassword"},
        )
        assert response.status_code == 401
        body = response.json()
        # HTTPException handler returns {"error": {"message": ...}}
        message = body.get("error", {}).get("message", "")
        assert "incorrect" in message.lower()

    def test_login_nonexistent_user(self, client):
        """Login with an unregistered email returns 401."""
        response = client.post(
            "/api/auth/login",
            json={"email": "nobody@test.com", "password": "somepassword"},
        )
        assert response.status_code == 401

    def test_login_invalid_email_format(self, client):
        """Login with an invalid email format returns 422."""
        response = client.post(
            "/api/auth/login",
            json={"email": "not-an-email", "password": "somepassword"},
        )
        assert response.status_code == 422


# ── Get Current User (/me) ────────────────────
class TestGetCurrentUser:
    """Tests for GET /api/auth/me."""

    @pytest.fixture()
    def auth_token(self, client):
        """Register a user and return their access token."""
        creds = {"email": "me@test.com", "password": "securepass123"}
        response = client.post("/api/auth/register", json=creds)
        return response.json()["access_token"]

    def test_get_me_with_valid_token(self, client, auth_token):
        """An authenticated request returns the user's profile."""
        response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "me@test.com"
        assert "password_hash" not in data

    def test_get_me_without_token(self, client):
        """A request without a token returns 401."""
        response = client.get("/api/auth/me")
        assert response.status_code == 401

    def test_get_me_with_invalid_token(self, client):
        """A request with a malformed token returns 401."""
        response = client.get(
            "/api/auth/me",
            headers={"Authorization": "Bearer not.a.valid.token"},
        )
        assert response.status_code == 401

    def test_get_me_with_tampered_token(self, client, auth_token):
        """A token with a modified payload returns 401."""
        # Tamper with the token by changing the last few characters
        tampered = auth_token[:-4] + "XXXX"
        response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {tampered}"},
        )
        assert response.status_code == 401


# ── Change password ───────────────────────────
class TestChangePassword:
    """Tests for POST /api/auth/change-password."""

    @pytest.fixture()
    def registered(self, client):
        """Register a user, returning (credentials, auth headers)."""
        creds = {"email": "pwchange@test.com", "password": "oldpassword1"}
        response = client.post("/api/auth/register", json=creds)
        headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
        return creds, headers

    def test_change_password_success(self, client, registered):
        """The new password works afterwards; the old one doesn't."""
        creds, headers = registered
        response = client.post(
            "/api/auth/change-password",
            json={
                "current_password": creds["password"],
                "new_password": "newpassword1",
            },
            headers=headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["token_type"] == "bearer"
        assert data["access_token"]
        assert data["user"]["email"] == creds["email"]
        assert "password_hash" not in data["user"]

        old_login = client.post("/api/auth/login", json=creds)
        assert old_login.status_code == 401
        new_login = client.post(
            "/api/auth/login",
            json={"email": creds["email"], "password": "newpassword1"},
        )
        assert new_login.status_code == 200

    def test_change_password_wrong_current(self, client, registered):
        """A wrong current password returns 401 and changes nothing."""
        creds, headers = registered
        response = client.post(
            "/api/auth/change-password",
            json={
                "current_password": "wrongpassword",
                "new_password": "newpassword1",
            },
            headers=headers,
        )
        assert response.status_code == 401
        # The old password still authenticates
        assert client.post("/api/auth/login", json=creds).status_code == 200

    def test_change_password_too_short(self, client, registered):
        """A new password under 8 characters returns 422."""
        creds, headers = registered
        response = client.post(
            "/api/auth/change-password",
            json={"current_password": creds["password"], "new_password": "short"},
            headers=headers,
        )
        assert response.status_code == 422

    def test_change_password_requires_auth(self, client):
        """Without a token the endpoint returns 401."""
        response = client.post(
            "/api/auth/change-password",
            json={"current_password": "x", "new_password": "newpassword1"},
        )
        assert response.status_code == 401

    def test_change_password_invalidates_older_tokens(self, client, registered):
        """Tokens issued before the change are rejected; the fresh one works.

        The other session's token is minted with an iat an hour in the
        past — a real earlier login would be flaky when register and the
        change land in the same wall-clock second (JWT iat is
        second-precision, so same-second tokens are grandfathered).
        """
        creds, headers = registered
        user_id = client.get("/api/auth/me", headers=headers).json()["id"]

        stale_token = jwt.encode(
            {
                "sub": str(user_id),
                "exp": datetime.now(UTC) + timedelta(hours=1),
                "iat": datetime.now(UTC) - timedelta(hours=1),
                "jti": uuid4().hex,
                "type": "access",
            },
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM,
        )
        stale_headers = {"Authorization": f"Bearer {stale_token}"}
        # The stale token works before the change
        assert client.get("/api/auth/me", headers=stale_headers).status_code == 200

        response = client.post(
            "/api/auth/change-password",
            json={
                "current_password": creds["password"],
                "new_password": "newpassword1",
            },
            headers=headers,
        )
        assert response.status_code == 200
        fresh_token = response.json()["access_token"]

        # The stale token is now dead everywhere …
        assert client.get("/api/auth/me", headers=stale_headers).status_code == 401
        # … and the fresh token from the response keeps this session alive
        fresh_headers = {"Authorization": f"Bearer {fresh_token}"}
        assert client.get("/api/auth/me", headers=fresh_headers).status_code == 200

    def test_change_password_rejects_token_without_iat(self, client, registered):
        """After a change, a token lacking iat can't be validated — rejected.

        Same policy as jti-less legacy tokens: without the claim the
        invalidation check can't run, so the token is refused.
        """
        creds, headers = registered
        user_id = client.get("/api/auth/me", headers=headers).json()["id"]
        client.post(
            "/api/auth/change-password",
            json={
                "current_password": creds["password"],
                "new_password": "newpassword1",
            },
            headers=headers,
        )
        no_iat_token = jwt.encode(
            {
                "sub": str(user_id),
                "exp": datetime.now(UTC) + timedelta(hours=1),
                "jti": uuid4().hex,
                "type": "access",
            },
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM,
        )
        response = client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {no_iat_token}"},
        )
        assert response.status_code == 401


# ── Change email ──────────────────────────────
class TestChangeEmail:
    """Tests for POST /api/auth/change-email."""

    @pytest.fixture()
    def registered(self, client):
        """Register a user, returning (credentials, auth headers)."""
        creds = {"email": "mailchange@test.com", "password": "securepass123"}
        response = client.post("/api/auth/register", json=creds)
        headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
        return creds, headers

    def test_change_email_success(self, client, registered):
        """The new email logs in; the old one doesn't; password unchanged."""
        creds, headers = registered
        response = client.post(
            "/api/auth/change-email",
            json={
                "current_password": creds["password"],
                "new_email": "renamed@test.com",
            },
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["email"] == "renamed@test.com"

        # /me reflects the new email
        me = client.get("/api/auth/me", headers=headers)
        assert me.json()["email"] == "renamed@test.com"

        # Old email no longer authenticates; new one does, same password
        assert client.post("/api/auth/login", json=creds).status_code == 401
        new_login = client.post(
            "/api/auth/login",
            json={"email": "renamed@test.com", "password": creds["password"]},
        )
        assert new_login.status_code == 200

    def test_change_email_wrong_password(self, client, registered):
        """A wrong current password returns 401 and changes nothing."""
        creds, headers = registered
        response = client.post(
            "/api/auth/change-email",
            json={
                "current_password": "wrongpassword",
                "new_email": "renamed@test.com",
            },
            headers=headers,
        )
        assert response.status_code == 401
        me = client.get("/api/auth/me", headers=headers)
        assert me.json()["email"] == creds["email"]

    def test_change_email_duplicate(self, client, registered):
        """An email held by another account returns 409."""
        client.post(
            "/api/auth/register",
            json={"email": "taken@test.com", "password": "securepass123"},
        )
        creds, headers = registered
        response = client.post(
            "/api/auth/change-email",
            json={
                "current_password": creds["password"],
                "new_email": "taken@test.com",
            },
            headers=headers,
        )
        assert response.status_code == 409

    def test_change_email_own_current_email_conflicts(self, client, registered):
        """Changing to the email already on the account is a 409 too.

        Same rule as register: the email must not exist — the UI
        prevents this no-op, the API surfaces it as the ordinary
        conflict.
        """
        creds, headers = registered
        response = client.post(
            "/api/auth/change-email",
            json={
                "current_password": creds["password"],
                "new_email": creds["email"],
            },
            headers=headers,
        )
        assert response.status_code == 409

    def test_change_email_invalid_format(self, client, registered):
        """An invalid email format returns 422."""
        creds, headers = registered
        response = client.post(
            "/api/auth/change-email",
            json={
                "current_password": creds["password"],
                "new_email": "not-an-email",
            },
            headers=headers,
        )
        assert response.status_code == 422

    def test_change_email_requires_auth(self, client):
        """Without a token the endpoint returns 401."""
        response = client.post(
            "/api/auth/change-email",
            json={"current_password": "x", "new_email": "renamed@test.com"},
        )
        assert response.status_code == 401

    def test_change_email_keeps_sessions_valid(self, client, registered):
        """Unlike a password change, existing tokens survive an email change."""
        creds, headers = registered
        response = client.post(
            "/api/auth/change-email",
            json={
                "current_password": creds["password"],
                "new_email": "renamed@test.com",
            },
            headers=headers,
        )
        assert response.status_code == 200
        # The very token used for the change still authenticates
        assert client.get("/api/auth/me", headers=headers).status_code == 200
