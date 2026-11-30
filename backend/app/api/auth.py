"""Authentication router — register, login, /me, logout, and the
change-password / change-email endpoints."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import credentials_exception, get_current_user, oauth2_scheme
from app.core.exceptions import ConflictError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_dummy_password,
    verify_password,
)
from app.models.user import User
from app.schemas.auth import (
    ChangeEmailRequest,
    ChangePasswordRequest,
    Token,
    UserCreate,
    UserLogin,
    UserResponse,
)
from app.services.token_blocklist import revoke_token

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Shared 401 body for "the current password you typed is wrong" — the
# bearer token itself was valid, the failed credential is the form field.
# Carries the same WWW-Authenticate header as every other 401 in the app.
_CURRENT_PASSWORD_WRONG = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail={
        "en": "Incorrect current password.",
        "de": "Das aktuelle Passwort ist falsch.",
    },
    headers={"WWW-Authenticate": "Bearer"},
)


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register(
    user_in: UserCreate,
    db: Session = Depends(get_db),
) -> Token:
    """Create a new user account and return a JWT token."""
    # Check if email is already registered
    existing = db.scalar(select(User).where(User.email == user_in.email))
    if existing is not None:
        # Burn time comparable to a real registration (bcrypt hashing)
        # so response timing can't be used to probe which emails exist.
        # The 409 itself stays — hiding account existence fully would
        # require an email-verification flow; the register rate limit
        # caps how fast this signal can be polled.
        hash_password(user_in.password)
        raise ConflictError(
            detail_en="A user with this email already exists.",
            detail_de="Ein Benutzer mit dieser E-Mail-Adresse existiert bereits.",
        )

    # Create the user with a hashed password
    user = User(
        email=user_in.email,
        password_hash=hash_password(user_in.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Return a token so the client is immediately authenticated
    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )


@router.post(
    "/login",
    response_model=Token,
    summary="Login and receive a JWT token",
)
def login(
    user_in: UserLogin,
    db: Session = Depends(get_db),
) -> Token:
    """Authenticate a user with email + password and return a JWT token."""
    user = db.scalar(select(User).where(User.email == user_in.email))
    if user is None:
        # Burn bcrypt time so the response takes as long as a real
        # login — otherwise "fast 401" reveals the email is unknown.
        verify_dummy_password(user_in.password)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "en": "Incorrect email or password.",
                "de": "Falsche E-Mail oder Passwort.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not verify_password(user_in.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "en": "Incorrect email or password.",
                "de": "Falsche E-Mail oder Passwort.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        user=UserResponse.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user",
)
def get_me(current_user: User = Depends(get_current_user)) -> User:
    """Return the profile of the logged-in user."""
    return current_user


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke the current access token (logout)",
)
def logout(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Revoke the presented access token server-side.

    The token is added to the blocklist until its natural expiry, so it
    can no longer be used — unlike client-side logout, which only
    deletes the token from the browser. Requires a valid (non-revoked)
    token; already-revoked tokens are rejected by get_current_user.
    """
    payload = decode_access_token(token)
    if payload is None or payload.get("jti") is None:
        raise credentials_exception

    expires_at = datetime.fromtimestamp(payload["exp"], tz=UTC)
    revoke_token(db, jti=payload["jti"], expires_at=expires_at)


@router.post(
    "/change-password",
    response_model=Token,
    summary="Change the account password (signs out all other sessions)",
)
def change_password(
    body: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Token:
    """Verify the current password and set the new one.

    Every JWT issued before this moment is rejected from now on (its
    iat claim vs. users.sessions_invalidated_at — see get_current_user),
    so all other devices are signed out. The response carries a fresh
    token, letting the current session continue without a re-login.

    The stamp is floored to whole seconds because JWT iat claims are
    integer timestamps — a microsecond-precise stamp could otherwise
    reject the fresh token minted in the same second. Tokens issued
    within that same second are grandfathered (a one-second grace
    window, irrelevant in practice).
    """
    if not verify_password(body.current_password, current_user.password_hash):
        raise _CURRENT_PASSWORD_WRONG

    current_user.password_hash = hash_password(body.new_password)
    current_user.sessions_invalidated_at = datetime.now(UTC).replace(
        microsecond=0
    )
    db.commit()

    return Token(
        access_token=create_access_token(subject=current_user.id),
        user=UserResponse.model_validate(current_user),
    )


@router.post(
    "/change-email",
    response_model=UserResponse,
    summary="Change the account email address",
)
def change_email(
    body: ChangeEmailRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> User:
    """Verify the current password and set the new email address.

    Existing sessions stay valid: tokens bind to the user id, not the
    email, so no invalidation is needed (unlike a password change).
    """
    if not verify_password(body.current_password, current_user.password_hash):
        raise _CURRENT_PASSWORD_WRONG

    # Same rule as register: the email must not be taken — including by
    # the user's own account (changing to the current email is a no-op
    # the UI prevents; here it surfaces as the ordinary 409).
    existing = db.scalar(select(User).where(User.email == body.new_email))
    if existing is not None:
        raise ConflictError(
            detail_en="A user with this email already exists.",
            detail_de="Ein Benutzer mit dieser E-Mail-Adresse existiert bereits.",
        )

    current_user.email = body.new_email
    db.commit()
    db.refresh(current_user)
    return current_user
