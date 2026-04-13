"""Compatibility wrapper for the auth application service."""

from backend.auth.application.services.auth_service import (
    AUTH_LOGIN_FAILED_CODE,
    AUTH_LOGIN_FAILED_MESSAGE,
    AuthService,
)

__all__ = ["AUTH_LOGIN_FAILED_CODE", "AUTH_LOGIN_FAILED_MESSAGE", "AuthService"]
