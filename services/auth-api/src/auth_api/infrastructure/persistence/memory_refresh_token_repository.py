"""Repositorio em memoria para sessoes de refresh token."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import TYPE_CHECKING

from auth_api.application.ports.refresh_token_repository import RefreshTokenRepositoryPort

if TYPE_CHECKING:
    from auth_api.domain.entities.refresh_token_session import RefreshTokenSession


class MemoryRefreshTokenRepository(RefreshTokenRepositoryPort):
    """Implementacao em memoria para desenvolvimento e testes locais."""

    def __init__(self) -> None:
        self._sessions: dict[str, RefreshTokenSession] = {}
        self._token_hashes: dict[str, str] = {}

    def save(self, session: RefreshTokenSession) -> None:
        """Persiste uma sessao e indexa pelo hash do refresh token."""

        previous_session = self._sessions.get(session.session_id)
        if previous_session is not None:
            self._token_hashes.pop(previous_session.refresh_token_hash, None)

        self._sessions[session.session_id] = session
        self._token_hashes[session.refresh_token_hash] = session.session_id

    def get_by_token_hash(self, token_hash: str) -> RefreshTokenSession | None:
        """Busca uma sessao pelo hash do refresh token."""

        session_id = self._token_hashes.get(token_hash)
        if session_id is None:
            return None

        return self._sessions.get(session_id)

    def get_by_session_id(self, session_id: str) -> RefreshTokenSession | None:
        """Busca uma sessao pelo identificador persistido."""

        return self._sessions.get(session_id)

    def revoke(self, session_id: str, revoked_at: datetime) -> bool:
        """Marca uma sessao como revogada permanentemente."""

        session = self._sessions.get(session_id)
        if session is None:
            return False

        revoked_status = type(session.status).REVOKED
        self._sessions[session_id] = replace(
            session,
            status=revoked_status,
            revoked_at=revoked_at,
        )
        return True
