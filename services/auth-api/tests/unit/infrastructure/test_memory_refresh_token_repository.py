"""Testes unitarios do repositorio em memoria de sessoes."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum

from auth_api.infrastructure.persistence import MemoryRefreshTokenRepository


class SessionStatus(str, Enum):
    """Status minimo usado pelos fakes de sessao dos testes."""

    ACTIVE = "ATIVO"
    REVOKED = "REVOGADO"


@dataclass(frozen=True, slots=True)
class FakeRefreshTokenSession:
    """Fake compativel com a entidade de dominio planejada."""

    session_id: str
    user_id: str
    refresh_token_hash: str
    status: SessionStatus
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None
    ip_address: str | None = None
    user_agent: str | None = None


def build_session(
    session_id: str = "session-001",
    token_hash: str = "token-hash",
) -> FakeRefreshTokenSession:
    """Cria uma sessao fake persistivel pelo repositorio em memoria."""

    current_time = datetime.now(UTC)
    return FakeRefreshTokenSession(
        session_id=session_id,
        user_id="user-001",
        refresh_token_hash=token_hash,
        status=SessionStatus.ACTIVE,
        created_at=current_time,
        expires_at=current_time + timedelta(hours=1),
        ip_address="127.0.0.1",
        user_agent="pytest",
    )


class TestMemoryRefreshTokenRepository:
    """Valida a implementacao em memoria do port de sessoes."""

    def test_save_indexes_session_by_id_and_token_hash(self) -> None:
        repository = MemoryRefreshTokenRepository()
        session = build_session()

        repository.save(session)

        assert repository.get_by_session_id(session.session_id) == session
        assert repository.get_by_token_hash(session.refresh_token_hash) == session

    def test_save_replaces_previous_token_hash_index_for_same_session(self) -> None:
        repository = MemoryRefreshTokenRepository()
        original_session = build_session(token_hash="old-token-hash")
        updated_session = build_session(token_hash="new-token-hash")

        repository.save(original_session)
        repository.save(updated_session)

        assert repository.get_by_token_hash("old-token-hash") is None
        assert repository.get_by_token_hash("new-token-hash") == updated_session

    def test_revoke_marks_session_as_revoked_and_preserves_lookup_by_token_hash(self) -> None:
        repository = MemoryRefreshTokenRepository()
        session = build_session()
        revoked_at = datetime.now(UTC)
        repository.save(session)

        revoked = repository.revoke(session.session_id, revoked_at)

        assert revoked is True
        revoked_session = repository.get_by_session_id(session.session_id)
        assert revoked_session is not None
        assert revoked_session.status == SessionStatus.REVOKED
        assert revoked_session.revoked_at == revoked_at
        assert repository.get_by_token_hash(session.refresh_token_hash) == revoked_session

    def test_revoke_returns_false_when_session_does_not_exist(self) -> None:
        repository = MemoryRefreshTokenRepository()

        revoked = repository.revoke("missing-session", datetime.now(UTC))

        assert revoked is False
