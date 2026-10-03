from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from auth_api.domain.session import (
    DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    Session,
    SessionStatus,
)
from auth_api.settings import AuthSettings

STARTED_AT = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)


def CriarSessao(
    *,
    StartedAt: datetime = STARTED_AT,
    InactivityTimeoutSeconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    AbsoluteTimeoutSeconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
) -> Session:
    return Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=StartedAt,
        inactivity_timeout_seconds=InactivityTimeoutSeconds,
        absolute_timeout_seconds=AbsoluteTimeoutSeconds,
    )


def test_PoliticaPadraoDoDominioEADoAuthSettings() -> None:
    # Evita que os defaults do dominio e da configuracao divirjam silenciosamente.
    settings = AuthSettings()

    assert DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS == 1800
    assert DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS == 43200
    assert settings.session_inactivity_timeout_seconds == DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS
    assert settings.session_absolute_timeout_seconds == DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS


def test_CreateSessionAtivaComExpiresAtNoTetoAbsoluto() -> None:
    session = CriarSessao()

    assert session.status == SessionStatus.ACTIVE
    assert session.is_active(STARTED_AT) is True
    assert session.expires_at == STARTED_AT + timedelta(
        seconds=DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS
    )
    assert session.absolute_expires_at == session.expires_at


def test_CreateSessionIniciaUltimaAtividadeNoStartedAt() -> None:
    session = CriarSessao()

    assert session.last_activity_at == STARTED_AT
    assert session.inactivity_expires_at == STARTED_AT + timedelta(
        seconds=DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS
    )


def test_CreateSessionRespeitaPoliticaInformada() -> None:
    session = CriarSessao(InactivityTimeoutSeconds=120, AbsoluteTimeoutSeconds=600)

    assert session.expires_at == STARTED_AT + timedelta(seconds=600)
    assert session.inactivity_expires_at == STARTED_AT + timedelta(seconds=120)


@pytest.mark.parametrize(
    ("Segundos", "Esperado"),
    [(1799, False), (1800, True)],
)
def test_InatividadeEncerraExatamenteNoLimite(Segundos: int, Esperado: bool) -> None:
    session = CriarSessao()
    agora = session.last_activity_at + timedelta(seconds=Segundos)

    assert session.is_expired(agora) is Esperado
    assert session.is_active(agora) is not Esperado


@pytest.mark.parametrize(
    ("Segundos", "Esperado"),
    [(43199, False), (43200, True)],
)
def test_TetoAbsolutoEncerraExatamenteNoLimiteMesmoComAtividadeRecente(
    Segundos: int,
    Esperado: bool,
) -> None:
    session = CriarSessao()
    agora = STARTED_AT + timedelta(seconds=Segundos)
    # Atividade a 10 segundos de distancia: a inatividade nao interfere no teste.
    session.update_last_activity(agora - timedelta(seconds=10))

    assert session.is_expired(agora) is Esperado
    assert session.is_active(agora) is not Esperado


def test_AtividadeNaoDeslocaOTetoAbsoluto() -> None:
    session = CriarSessao()
    expires_at_original = session.expires_at

    for minutos in range(10, 700, 10):
        session.update_last_activity(STARTED_AT + timedelta(minutes=minutos))

    assert session.absolute_expires_at == STARTED_AT + timedelta(
        seconds=DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS
    )
    assert session.expires_at == expires_at_original
    assert session.started_at == STARTED_AT
    assert session.is_expired(STARTED_AT + timedelta(seconds=43200)) is True


def test_UpdateLastActivityAvancaParaInstanteMaior() -> None:
    session = CriarSessao()
    t2 = STARTED_AT + timedelta(minutes=10)

    assert session.update_last_activity(t2) is True
    assert session.last_activity_at == t2
    assert session.updated_at == t2


def test_UpdateLastActivityNaoRetrocede() -> None:
    session = CriarSessao()
    t2 = STARTED_AT + timedelta(minutes=10)
    t1 = STARTED_AT + timedelta(minutes=5)
    session.update_last_activity(t2)

    assert session.update_last_activity(t1) is False
    assert session.last_activity_at == t2
    assert session.updated_at == t2


def test_UpdateLastActivityComInstanteIgualNaoAltera() -> None:
    session = CriarSessao()
    t2 = STARTED_AT + timedelta(minutes=10)
    session.update_last_activity(t2)

    assert session.update_last_activity(t2) is False
    assert session.last_activity_at == t2


@pytest.mark.parametrize(
    ("Encerrar", "StatusEsperado", "MotivoEsperado"),
    [
        (lambda session, at: session.revoke(at=at, reason="logout_forcado"), SessionStatus.REVOKED, "logout_forcado"),
        (
            lambda session, at: session.mark_compromised(at=at, reason="refresh_reuse"),
            SessionStatus.COMPROMISED,
            "refresh_reuse",
        ),
        (lambda session, at: session.mark_logged_out(at=at), SessionStatus.LOGGED_OUT, "logged_out"),
    ],
)
def test_EncerramentoPorDecisaoNaoEClassificadoComoExpiracao(
    Encerrar,
    StatusEsperado: SessionStatus,
    MotivoEsperado: str,
) -> None:
    # REVOKED, COMPROMISED e LOGGED_OUT sao encerramentos por decisao. Dentro das
    # duas janelas temporais eles nao podem ser confundidos com expiracao: o refresh
    # da TASK-AUTH-015 cria sessao nova apenas para expiracao temporal.
    session = CriarSessao()
    encerrado_em = STARTED_AT + timedelta(minutes=10)

    Encerrar(session, encerrado_em)

    assert session.status == StatusEsperado
    assert session.ended_at == encerrado_em
    assert session.end_reason == MotivoEsperado
    assert session.is_expired(encerrado_em) is False
    assert session.is_active(encerrado_em) is False


def test_MarkExpiredRegistraStatusEMotivoDeExpiracao() -> None:
    session = CriarSessao()
    expirado_em = STARTED_AT + timedelta(seconds=1800)

    session.mark_expired(expirado_em)

    assert session.status == SessionStatus.EXPIRED
    assert session.ended_at == expirado_em
    assert session.end_reason == "expired"
    assert session.is_expired(expirado_em) is True
    assert session.is_active(expirado_em) is False


def test_StatusExpiredMantemIsExpiredMesmoDentroDasJanelas() -> None:
    session = CriarSessao()
    session.mark_expired(STARTED_AT)

    assert session.is_expired(STARTED_AT) is True


def test_SessionNaoCarregaComportamentoDeConfirmacaoDeAtividade() -> None:
    session = CriarSessao()

    assert not hasattr(session, "activity_confirmation_required_at")
    assert not hasattr(session, "confirmed_at")
    assert not hasattr(session, "requires_activity_confirmation")
    assert not hasattr(session, "confirm_activity")
    assert not hasattr(session, "seconds_remaining")
