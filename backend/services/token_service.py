"""Compatibility wrapper for the auth token service."""

from backend.auth.infrastructure.security.token_service import JwtTokenService

__all__ = ["JwtTokenService"]
