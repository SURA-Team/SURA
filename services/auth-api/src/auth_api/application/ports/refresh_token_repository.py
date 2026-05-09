"""Resumo: contrato de persistencia de sessoes de refresh token."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from auth_api.domain.entities.refresh_token_session import RefreshTokenSession


class RefreshTokenRepositoryPort(Protocol):
    """Porta para persistir e invalidar sessoes de refresh token.

    O contrato trabalha com hash do refresh token, nunca com o token bruto.
    Quando a implementacao real de JWT estiver disponivel, `session_id` podera
    vir das claims do refresh token validado.
    """

    def save(self, session: RefreshTokenSession) -> None: ...

    def get_by_token_hash(self, token_hash: str) -> RefreshTokenSession | None: ...

    def get_by_session_id(self, session_id: str) -> RefreshTokenSession | None: ...

    def revoke(self, session_id: str, revoked_at: datetime) -> bool: ...
