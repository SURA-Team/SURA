"""Schemas e contratos HTTP do auth-api."""

from auth_api.api.schemas.auth import (
    AuthorizationCacheInvalidationRequest,
    AuthTokenResponse,
    AuthUserResponse,
    ChangePasswordRequest,
    CurrentUserResponse,
    CurrentUserSessionData,
    CurrentUserUserData,
    LoginRequest,
    LogoutResponse,
    PasswordForgotRequest,
    PasswordForgotResponse,
    PasswordResetResponse,
    RefreshTokenRequest,
    ResetPasswordRequest,
    ServiceTokenRequest,
    TemporaryPasswordIssueRequest,
    VerifyPasswordCodeRequest,
    VerifyPasswordCodeResponse,
)

__all__ = [
    "AuthTokenResponse",
    "AuthUserResponse",
    "AuthorizationCacheInvalidationRequest",
    "ChangePasswordRequest",
    "CurrentUserResponse",
    "CurrentUserSessionData",
    "CurrentUserUserData",
    "LoginRequest",
    "LogoutResponse",
    "PasswordForgotRequest",
    "PasswordForgotResponse",
    "PasswordResetResponse",
    "RefreshTokenRequest",
    "ResetPasswordRequest",
    "ServiceTokenRequest",
    "TemporaryPasswordIssueRequest",
    "VerifyPasswordCodeRequest",
    "VerifyPasswordCodeResponse",
]

