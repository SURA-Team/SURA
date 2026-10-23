"""Port da invalidacao do cache de autorizacao na Auth API (ADR-030)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class AuthorizationCacheInvalidator(Protocol):
    def invalidate_all(self, correlation_id: str | None) -> None:
        """Levanta `AuthorizationCacheUnavailableError` sem a confirmacao da Auth API."""
        ...

    def invalidate_users(self, user_ids: Sequence[str], correlation_id: str | None) -> None:
        """Invalida o cache dos usuarios informados; lista vazia nao chama a Auth API.

        Levanta `AuthorizationCacheUnavailableError` sem a confirmacao da Auth API.
        """
        ...
