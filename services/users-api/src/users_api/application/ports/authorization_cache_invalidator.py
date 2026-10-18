"""Port da invalidacao do cache de autorizacao na Auth API (ADR-030)."""

from __future__ import annotations

from typing import Protocol


class AuthorizationCacheInvalidator(Protocol):
    def invalidate_all(self, correlation_id: str | None) -> None:
        """Levanta `AuthorizationCacheUnavailableError` sem a confirmacao da Auth API."""
        ...
