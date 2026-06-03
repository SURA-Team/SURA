from __future__ import annotations

from datetime import UTC, datetime, timedelta

from auth_api.domain.session import Session, SessionStatus
from auth_api.infrastructure.repositories import InMemorySessionRepository
from auth_api.settings import DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS


def CriarSessao(
    *,
    SessionId: str = "session-001",
    UserId: str = "user-001",
    StartedAt: datetime | None = None,
    SessionTtlSeconds: int = 3600,
) -> Session:
    return Session.create(
        session_id=SessionId,
        user_id=UserId,
        started_at=StartedAt or datetime.now(UTC),
        session_ttl_seconds=SessionTtlSeconds,
    )


def test_SaveEGetByIdRetornaSessaoPorSessionId() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()

    repositorio.save(sessao)

    sessao_salva = repositorio.get_by_id(sessao.session_id)

    assert sessao_salva is not None
    assert sessao_salva.session_id == sessao.session_id
    assert sessao_salva.user_id == sessao.user_id


def test_GetByIdRetornaNoneParaSessaoInexistente() -> None:
    repositorio = InMemorySessionRepository()

    assert repositorio.get_by_id("session-inexistente") is None


def test_GetActiveByIdRetornaSessaoAtiva() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)

    sessao_ativa = repositorio.get_active_by_id(sessao.session_id)

    assert sessao_ativa is not None
    assert sessao_ativa.status == SessionStatus.ACTIVE


def test_GetActiveByIdNaoRetornaSessaoExpirada() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao(
        StartedAt=datetime.now(UTC) - timedelta(seconds=10),
        SessionTtlSeconds=1,
    )
    repositorio.save(sessao)

    assert repositorio.get_active_by_id(sessao.session_id) is None


def test_MarkExpiredAlteraStatusDaSessao() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)

    assert repositorio.mark_expired(sessao.session_id) is True

    sessao_expirada = repositorio.get_by_id(sessao.session_id)

    assert sessao_expirada is not None
    assert sessao_expirada.status == SessionStatus.EXPIRED


def test_RevokeAlteraStatusERegistraMotivo() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)

    assert repositorio.revoke(sessao.session_id, "logout_forcado") is True

    sessao_revogada = repositorio.get_by_id(sessao.session_id)

    assert sessao_revogada is not None
    assert sessao_revogada.status == SessionStatus.REVOKED
    assert sessao_revogada.end_reason == "logout_forcado"
    assert sessao_revogada.ended_at is not None


def test_MarkLoggedOutAlteraStatusERegistraMotivo() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)

    assert repositorio.mark_logged_out(sessao.session_id, "logout") is True

    sessao_encerrada = repositorio.get_by_id(sessao.session_id)

    assert sessao_encerrada is not None
    assert sessao_encerrada.status == SessionStatus.LOGGED_OUT
    assert sessao_encerrada.end_reason == "logout"
    assert sessao_encerrada.ended_at is not None


def test_MarkCompromisedAlteraStatusERegistraMotivo() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)

    assert repositorio.mark_compromised(sessao.session_id, "reuse_detectado") is True

    sessao_comprometida = repositorio.get_by_id(sessao.session_id)

    assert sessao_comprometida is not None
    assert sessao_comprometida.status == SessionStatus.COMPROMISED
    assert sessao_comprometida.end_reason == "reuse_detectado"
    assert sessao_comprometida.ended_at is not None


def test_UpdateLastActivityAtualizaHorario() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    activity_at = datetime.now(UTC) + timedelta(minutes=5)
    repositorio.save(sessao)

    assert repositorio.update_last_activity(sessao.session_id, activity_at) is True

    sessao_atualizada = repositorio.get_by_id(sessao.session_id)

    assert sessao_atualizada is not None
    assert sessao_atualizada.last_activity_at == activity_at
    assert sessao_atualizada.updated_at == activity_at


def test_ExtendSessionPorConfirmacaoDeAtividadeAtualizaSessao() -> None:
    repositorio = InMemorySessionRepository()
    started_at = datetime.now(UTC)
    confirmed_at = started_at + timedelta(minutes=50)
    new_expires_at = confirmed_at + timedelta(hours=1)
    sessao = CriarSessao(StartedAt=started_at)
    repositorio.save(sessao)

    assert repositorio.extend_session(sessao.session_id, new_expires_at, confirmed_at) is True

    sessao_estendida = repositorio.get_by_id(sessao.session_id)

    assert sessao_estendida is not None
    assert sessao_estendida.expires_at == new_expires_at
    assert sessao_estendida.confirmed_at == confirmed_at
    assert sessao_estendida.last_activity_at == confirmed_at
    assert sessao_estendida.activity_confirmation_required_at == confirmed_at + timedelta(
        seconds=DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS
    )


def test_ExtendSessionNaoAlteraNemDependeDeRefreshToken() -> None:
    repositorio = InMemorySessionRepository()
    started_at = datetime.now(UTC)
    confirmed_at = started_at + timedelta(minutes=50)
    sessao = CriarSessao(StartedAt=started_at)
    repositorio.save(sessao)

    resultado = repositorio.extend_session(
        sessao.session_id,
        confirmed_at + timedelta(hours=1),
        confirmed_at,
    )
    sessao_estendida = repositorio.get_by_id(sessao.session_id)

    assert resultado is True
    assert sessao_estendida is not None
    assert not hasattr(sessao_estendida, "refresh_token")
    assert not hasattr(sessao_estendida, "refresh_token_id")


def test_OperacoesRetornamFalseParaSessaoInexistente() -> None:
    repositorio = InMemorySessionRepository()
    now = datetime.now(UTC)

    assert repositorio.mark_expired("session-inexistente") is False
    assert repositorio.extend_session("session-inexistente", now + timedelta(hours=1), now) is False
    assert repositorio.revoke("session-inexistente", "motivo") is False
    assert repositorio.mark_logged_out("session-inexistente", "motivo") is False
    assert repositorio.mark_compromised("session-inexistente", "motivo") is False
    assert repositorio.update_last_activity("session-inexistente", now) is False
