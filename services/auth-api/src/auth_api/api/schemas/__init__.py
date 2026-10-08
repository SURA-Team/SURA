"""Schemas e contratos HTTP do auth-api."""

from auth_api.api.schemas.auth import (
    AuthTokenResponse,
    AuthUserResponse,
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
)

__all__ = [
    "AuthTokenResponse",
    "AuthUserResponse",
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
]

