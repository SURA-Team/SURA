"""Schemas e contratos HTTP do auth-api."""

from auth_api.api.schemas.auth import (
    AuthTokenResponse,
    AuthUserResponse,
    ConfirmActivityRequest,
    CurrentUserResponse,
    CurrentUserSessionData,
    CurrentUserUserData,
    LoginRequest,
    LogoutResponse,
    PasswordForgotRequest,
    PasswordForgotResponse,
    PasswordResetRequest,
    PasswordResetResponse,
    RefreshTokenRequest,
    SessionActivityResponse,
)

__all__ = [
    "AuthTokenResponse",
    "AuthUserResponse",
    "ConfirmActivityRequest",
    "CurrentUserResponse",
    "CurrentUserSessionData",
    "CurrentUserUserData",
    "LoginRequest",
    "LogoutResponse",
    "PasswordForgotRequest",
    "PasswordForgotResponse",
    "PasswordResetRequest",
    "PasswordResetResponse",
    "RefreshTokenRequest",
    "SessionActivityResponse",
]

