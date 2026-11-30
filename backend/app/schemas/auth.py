"""Pydantic schemas for authentication — UserCreate, UserResponse, Token."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """Request body for user registration."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)


class UserLogin(BaseModel):
    """Request body for user login."""

    email: EmailStr
    password: str


class ChangePasswordRequest(BaseModel):
    """Request body for changing the account password.

    The same length rules as UserCreate apply to the new password
    (8–72 characters; 72 is bcrypt's input limit).
    """

    current_password: str
    new_password: str = Field(..., min_length=8, max_length=72)


class ChangeEmailRequest(BaseModel):
    """Request body for changing the account email address."""

    current_password: str
    new_email: EmailStr


class UserResponse(BaseModel):
    """User data returned to the client (never exposes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    created_at: datetime


class Token(BaseModel):
    """JWT token response returned after successful login/registration."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
