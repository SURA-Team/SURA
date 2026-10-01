from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy.pool import StaticPool

from auth_api.domain.session import Session, SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    PostgresSessionRepository,
    PostgresUserRepository,
)


def test_SaveEGetByIdRetornaSessaoPersistida() -> None:
    repository = _build_repository()
    session = _create_session()

    repository.save(session)
    persisted_session = repository.get_by_id("session-001")

    assert persisted_session is not None
    assert persisted_session.session_id == "session-001"
    assert persisted_session.user_id == "user-001"
    assert persisted_session.status == SessionStatus.ACTIVE
    assert persisted_session.expires_at == session.expires_at


def test_GetActiveByIdRetornaSomenteSessaoAtivaENaoExpirada() -> None:
    repository = _build_repository()
    active_session = _create_session(SessionId="session-active")
    expired_session = _create_session(SessionId="session-expired")
    expired_session.expires_at = datetime.now(UTC) - timedelta(seconds=1)

    repository.save(active_session)
    repository.save(expired_session)

    assert repository.get_active_by_id("session-active") is not None
    assert repository.get_active_by_id("session-expired") is None


def test_ExtendSessionAtualizaExpiracaoConfirmacaoEAtividade() -> None:
    repository = _build_repository(activity_prompt_after_seconds=1200)
    session = _create_session()
    repository.save(session)
    confirmed_at = session.started_at + timedelta(minutes=10)
    new_expires_at = confirmed_at + timedelta(hours=1)

    was_extended = repository.extend_session("session-001", new_expires_at, confirmed_at)
    persisted_session = repository.get_by_id("session-001")

    assert was_extended is True
    assert persisted_session is not None
    assert persisted_session.expires_at == new_expires_at
    assert persisted_session.confirmed_at == confirmed_at
    assert persisted_session.last_activity_at == confirmed_at
    assert persisted_session.activity_confirmation_required_at == confirmed_at + timedelta(
        seconds=1200
    )


def test_MarkExpiredLoggedOutRevokedECompromisedAtualizamStatusEMotivo() -> None:
    repository = _build_repository()

    for session_id, action, expected_status, reason in [
        ("expired", repository.mark_expired, SessionStatus.EXPIRED, "expired"),
        ("logged-out", repository.mark_logged_out, SessionStatus.LOGGED_OUT, "logout"),
        ("revoked", repository.revoke, SessionStatus.REVOKED, "admin"),
        ("compromised", repository.mark_compromised, SessionStatus.COMPROMISED, "reuse"),
    ]:
        repository.save(_create_session(SessionId=session_id))

        if expected_status == SessionStatus.EXPIRED:
            result = action(session_id)
        else:
            result = action(session_id, reason)

        persisted_session = repository.get_by_id(session_id)

        assert result is True
        assert persisted_session is not None
        assert persisted_session.status == expected_status
        assert persisted_session.end_reason == reason
        assert persisted_session.ended_at is not None


def test_UpdateLastActivityAtualizaHorarioSemEstenderExpiracao() -> None:
    repository = _build_repository()
    session = _create_session()
    repository.save(session)
    new_activity_at = session.started_at + timedelta(minutes=10)

    updated = repository.update_last_activity("session-001", new_activity_at)
    persisted_session = repository.get_by_id("session-001")

    assert updated is True
    assert persisted_session is not None
    assert persisted_session.last_activity_at == new_activity_at
    assert persisted_session.expires_at == session.expires_at


def test_OperacoesRetornamFalseParaSessaoInexistente() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    assert repository.mark_expired("missing") is False
    assert repository.extend_session("missing", now + timedelta(hours=1), now) is False
    assert repository.revoke("missing", "admin") is False
    assert repository.mark_logged_out("missing", "logout") is False
    assert repository.mark_compromised("missing", "reuse") is False
    assert repository.update_last_activity("missing", now) is False


def test_RevokeActiveByUserRevogaSessoesAtivasDoUsuario() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    repository.save(_create_session("session-a"))
    repository.save(_create_session("session-b"))

    revogadas = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 2
    assert repository.get_by_id("session-a").status == SessionStatus.REVOKED
    assert repository.get_by_id("session-a").end_reason == "password_reset"
    assert repository.get_by_id("session-b").status == SessionStatus.REVOKED


def test_RevokeActiveByUserNaoRevogaSessaoJaRevogada() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    repository.save(_create_session("session-001"))
    repository.revoke("session-001", "motivo-anterior")

    revogadas = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 0
    assert repository.get_by_id("session-001").status == SessionStatus.REVOKED
    assert repository.get_by_id("session-001").end_reason == "motivo-anterior"


def test_RevokeActiveByUserNaoRevogaSessoesDeOutroUsuario() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    sessao_alvo = _create_session("session-alvo")
    sessao_outro = Session.create(
        session_id="session-outro",
        user_id="user-outro",
        started_at=now - timedelta(seconds=10),
        session_ttl_seconds=3600,
        activity_prompt_after_seconds=2700,
    )

    repository.save(sessao_alvo)
    repository.save(sessao_outro)

    revogadas = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 1
    assert repository.get_by_id("session-alvo").status == SessionStatus.REVOKED
    assert repository.get_by_id("session-outro").status == SessionStatus.ACTIVE


def test_RevokeActiveByUserNaoRevogaSessaoExpirada() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)
    sessao_expirada = Session.create(
        session_id="session-expirada",
        user_id="user-001",
        started_at=now - timedelta(days=2),
        session_ttl_seconds=3600,
        activity_prompt_after_seconds=2700,
    )

    repository.save(sessao_expirada)

    revogadas = repository.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 0
    assert repository.get_by_id("session-expirada").status == SessionStatus.ACTIVE


def test_RevokeActiveByUserRetornaZeroParaUsuarioSemSessoes() -> None:
    repository = _build_repository()
    now = datetime.now(UTC)

    assert repository.revoke_active_by_user("user-inexistente", now, "password_reset") == 0


def _build_repository(*, activity_prompt_after_seconds: int = 2700) -> PostgresSessionRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    PostgresUserRepository(session_factory).save(
        User(
            user_id="user-001",
            email="admin@sura.local",
            password_hash="hash-seguro",
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )
    return PostgresSessionRepository(
        session_factory,
        activity_prompt_after_seconds=activity_prompt_after_seconds,
    )


def _create_session(SessionId: str = "session-001") -> Session:
    return Session.create(
        session_id=SessionId,
        user_id="user-001",
        started_at=datetime.now(UTC) - timedelta(seconds=10),
        session_ttl_seconds=3600,
        activity_prompt_after_seconds=2700,
    )
