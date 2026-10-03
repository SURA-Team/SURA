from __future__ import annotations

import random
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

from auth_api.domain.session import (
    DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    Session,
    SessionStatus,
)
from auth_api.infrastructure.repositories import InMemorySessionRepository


def CriarSessao(
    *,
    SessionId: str = "session-001",
    UserId: str = "user-001",
    StartedAt: datetime | None = None,
    DeviceId: str | None = None,
    InactivityTimeoutSeconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    AbsoluteTimeoutSeconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
) -> Session:
    return Session.create(
        session_id=SessionId,
        user_id=UserId,
        started_at=StartedAt or datetime.now(UTC),
        device_id=DeviceId,
        inactivity_timeout_seconds=InactivityTimeoutSeconds,
        absolute_timeout_seconds=AbsoluteTimeoutSeconds,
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


def test_GetActiveByIdNaoRetornaSessaoExpiradaPorInatividade() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao(StartedAt=datetime.now(UTC) - timedelta(seconds=1801))
    repositorio.save(sessao)

    assert repositorio.get_active_by_id(sessao.session_id) is None


def test_GetActiveByIdNaoRetornaSessaoExpiradaPeloTetoAbsoluto() -> None:
    repositorio = InMemorySessionRepository()
    agora = datetime.now(UTC)
    sessao = CriarSessao(StartedAt=agora - timedelta(seconds=43200))
    repositorio.save(sessao)
    repositorio.update_last_activity(sessao.session_id, agora - timedelta(seconds=10))

    assert repositorio.get_active_by_id(sessao.session_id) is None


def test_MarkExpiredIfDueExpiraSessaoVencidaUmaUnicaVez() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)
    vencimento = sessao.started_at + timedelta(seconds=1800)

    assert repositorio.mark_expired_if_due(sessao.session_id, vencimento) is True
    # A segunda tentativa nao efetiva nenhuma transicao: a sessao ja esta EXPIRED.
    assert repositorio.mark_expired_if_due(sessao.session_id, vencimento) is False

    sessao_expirada = repositorio.get_by_id(sessao.session_id)

    assert sessao_expirada is not None
    assert sessao_expirada.status == SessionStatus.EXPIRED
    assert sessao_expirada.end_reason == "expired"
    assert sessao_expirada.ended_at == vencimento


def test_MarkExpiredIfDueNaoExpiraSessaoAindaValida() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)

    assert repositorio.mark_expired_if_due(
        sessao.session_id,
        sessao.started_at + timedelta(seconds=1799),
    ) is False
    assert repositorio.get_by_id(sessao.session_id).status == SessionStatus.ACTIVE


def test_MarkExpiredIfDueRespeitaAtividadeMaisRecenteQueALeituraAntiga() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)
    repositorio.update_last_activity(sessao.session_id, sessao.started_at + timedelta(seconds=1799))

    # A decisao de expirar foi tomada sobre uma leitura anterior a atividade.
    assert repositorio.mark_expired_if_due(
        sessao.session_id,
        sessao.started_at + timedelta(seconds=1800),
    ) is False
    assert repositorio.get_by_id(sessao.session_id).status == SessionStatus.ACTIVE


def test_MarkExpiredIfDueExpiraPeloTetoMesmoComAtividadeRecente() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)
    teto = sessao.started_at + timedelta(seconds=43200)
    repositorio.update_last_activity(sessao.session_id, teto - timedelta(seconds=10))

    assert repositorio.mark_expired_if_due(sessao.session_id, teto) is True


def test_MarkExpiredIfDueNuncaAlteraSessaoEncerradaPorDecisao() -> None:
    repositorio = InMemorySessionRepository()
    agora = datetime.now(UTC)
    casos = {
        "session-revogada": lambda: repositorio.revoke("session-revogada", "motivo"),
        "session-logout": lambda: repositorio.mark_logged_out("session-logout", "logout"),
        "session-comprometida": lambda: repositorio.mark_compromised("session-comprometida", "reuse"),
    }
    status_esperados = {
        "session-revogada": SessionStatus.REVOKED,
        "session-logout": SessionStatus.LOGGED_OUT,
        "session-comprometida": SessionStatus.COMPROMISED,
    }

    for session_id, encerrar in casos.items():
        repositorio.save(CriarSessao(SessionId=session_id, StartedAt=agora))
        encerrar()

        # Muito alem de qualquer janela: o tempo nao pode reclassificar o status.
        assert repositorio.mark_expired_if_due(session_id, agora + timedelta(days=2)) is False
        assert repositorio.get_by_id(session_id).status == status_esperados[session_id]


def test_MarkExpiredIfDueConcorrenteTemExatamenteUmVencedor() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)
    vencimento = sessao.started_at + timedelta(seconds=1800)

    with ThreadPoolExecutor(max_workers=8) as executor:
        resultados = list(
            executor.map(
                lambda _: repositorio.mark_expired_if_due(sessao.session_id, vencimento),
                range(16),
            )
        )

    assert resultados.count(True) == 1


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


def test_UpdateLastActivityAvancaHorarioEmSessaoAtiva() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    activity_at = datetime.now(UTC) + timedelta(minutes=5)
    repositorio.save(sessao)

    assert repositorio.update_last_activity(sessao.session_id, activity_at) is True

    sessao_atualizada = repositorio.get_by_id(sessao.session_id)

    assert sessao_atualizada is not None
    assert sessao_atualizada.last_activity_at == activity_at
    assert sessao_atualizada.updated_at == activity_at


def test_UpdateLastActivityNaoRetrocedeNemAceitaInstanteIgual() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)
    t2 = sessao.started_at + timedelta(minutes=10)
    t1 = sessao.started_at + timedelta(minutes=5)

    assert repositorio.update_last_activity(sessao.session_id, t2) is True
    assert repositorio.update_last_activity(sessao.session_id, t1) is False
    assert repositorio.get_by_id(sessao.session_id).last_activity_at == t2
    assert repositorio.update_last_activity(sessao.session_id, t2) is False
    assert repositorio.get_by_id(sessao.session_id).last_activity_at == t2


def test_UpdateLastActivityNaoEscreveEmSessaoEncerrada() -> None:
    repositorio = InMemorySessionRepository()
    agora = datetime.now(UTC)
    casos = {
        "session-revogada": lambda: repositorio.revoke("session-revogada", "motivo"),
        "session-logout": lambda: repositorio.mark_logged_out("session-logout", "logout"),
        "session-comprometida": lambda: repositorio.mark_compromised("session-comprometida", "reuse"),
        "session-expirada": lambda: repositorio.mark_expired_if_due(
            "session-expirada",
            agora + timedelta(seconds=1800),
        ),
    }

    for session_id, encerrar in casos.items():
        sessao = CriarSessao(SessionId=session_id, StartedAt=agora)
        repositorio.save(sessao)
        encerrar()

        assert repositorio.update_last_activity(session_id, agora + timedelta(minutes=5)) is False
        assert repositorio.get_by_id(session_id).last_activity_at == agora


def test_UpdateLastActivityConcorrenteConvergeParaOMaiorInstante() -> None:
    repositorio = InMemorySessionRepository()
    sessao = CriarSessao()
    repositorio.save(sessao)
    instantes = [sessao.started_at + timedelta(seconds=segundo) for segundo in range(1, 51)]
    random.shuffle(instantes)

    with ThreadPoolExecutor(max_workers=8) as executor:
        list(
            executor.map(
                lambda instante: repositorio.update_last_activity(sessao.session_id, instante),
                instantes,
            )
        )

    assert repositorio.get_by_id(sessao.session_id).last_activity_at == max(instantes)


def test_OperacoesRetornamFalseParaSessaoInexistente() -> None:
    repositorio = InMemorySessionRepository()

    assert repositorio.mark_expired_if_due("session-inexistente", datetime.now(UTC)) is False
    assert repositorio.revoke("session-inexistente", "motivo") is False
    assert repositorio.mark_logged_out("session-inexistente", "motivo") is False
    assert repositorio.mark_compromised("session-inexistente", "motivo") is False
    assert (
        repositorio.update_last_activity("session-inexistente", datetime.now(UTC)) is False
    )


def test_RevokeActiveByUserRevogaSessoesAtivasDoUsuario() -> None:
    repositorio = InMemorySessionRepository()
    started_at = datetime.now(UTC)
    revoked_at = started_at + timedelta(minutes=5)
    sessao_1 = CriarSessao(SessionId="session-001", UserId="user-alvo", StartedAt=started_at)
    sessao_2 = CriarSessao(SessionId="session-002", UserId="user-alvo", StartedAt=started_at)
    repositorio.save(sessao_1)
    repositorio.save(sessao_2)

    revogadas = repositorio.revoke_active_by_user("user-alvo", revoked_at, "password_reset")
    sessao_1_revogada = repositorio.get_by_id("session-001")
    sessao_2_revogada = repositorio.get_by_id("session-002")

    assert revogadas == 2
    assert sessao_1_revogada.status == SessionStatus.REVOKED
    assert sessao_2_revogada.status == SessionStatus.REVOKED
    assert sessao_1_revogada.ended_at == revoked_at
    assert sessao_2_revogada.ended_at == revoked_at


def test_RevokeActiveByUserNaoRevogaSessoesDeOutroUsuario() -> None:
    repositorio = InMemorySessionRepository()
    now = datetime.now(UTC)
    sessao_alvo = CriarSessao(SessionId="session-alvo", UserId="user-alvo")
    sessao_outro = CriarSessao(SessionId="session-outro", UserId="user-outro")
    repositorio.save(sessao_alvo)
    repositorio.save(sessao_outro)

    revogadas = repositorio.revoke_active_by_user("user-alvo", now, "password_reset")

    assert revogadas == 1
    assert repositorio.get_by_id("session-alvo").status == SessionStatus.REVOKED
    assert repositorio.get_by_id("session-outro").status == SessionStatus.ACTIVE


def test_RevokeActiveByUserNaoRevogaSessaoJaRevogada() -> None:
    repositorio = InMemorySessionRepository()
    now = datetime.now(UTC)
    sessao = CriarSessao(UserId="user-001")
    repositorio.save(sessao)
    repositorio.revoke(sessao.session_id, "motivo-anterior")

    revogadas = repositorio.revoke_active_by_user("user-001", now, "password_reset")

    assert revogadas == 0


def test_RevokeActiveByUserRetornaZeroParaUsuarioSemSessoes() -> None:
    repositorio = InMemorySessionRepository()
    now = datetime.now(UTC)

    assert repositorio.revoke_active_by_user("user-inexistente", now, "password_reset") == 0
