"""Paridade da politica da sessao deslizante entre memoria e Postgres (TASK-AUTH-015).

Os dois repositories precisam responder de forma identica sobre validade temporal.
Em memoria a decisao vem de `Session.is_active`; no Postgres, de predicados SQL. Os
testes abaixo rodam contra os dois para que qualquer divergencia falhe.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.pool import StaticPool

from auth_api.domain.session import Session, SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemorySessionRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
)

AGORA = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)


def _build_in_memory() -> InMemorySessionRepository:
    return InMemorySessionRepository()


def _build_postgres() -> PostgresSessionRepository:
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

    return PostgresSessionRepository(session_factory)


BUILDERS = [
    pytest.param(_build_in_memory, id="memoria"),
    pytest.param(_build_postgres, id="postgres"),
]


def _sessao_legada(
    *,
    SessionId: str,
    StartedAt: datetime,
    ExpiresAtLegado: datetime,
    LastActivityAt: datetime,
    DeviceId: str | None = None,
) -> Session:
    """Monta uma sessao como as gravadas antes da TASK-AUTH-015.

    O `expires_at` e informado diretamente, com a semantica antiga de janela fixa
    (podendo ser menor ou muito maior que o teto de 12 horas), para provar que ele
    nao decide mais a validade.
    """

    return Session(
        session_id=SessionId,
        user_id="user-001",
        started_at=StartedAt,
        expires_at=ExpiresAtLegado,
        last_activity_at=LastActivityAt,
        created_at=StartedAt,
        updated_at=LastActivityAt,
        status=SessionStatus.ACTIVE,
        device_id=DeviceId,
    )


@pytest.mark.parametrize("Builder", BUILDERS)
def test_ExpiresAtLegadoMenorQueOTetoNaoEncerraASessao(
    Builder: Callable[[], object],
) -> None:
    # started_at 08:00, expires_at legado 09:00, atividade 09:55, agora 10:00.
    # O teto real e 20:00 e a inatividade nao completou 30 min: a sessao esta ativa.
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-legada-curta",
            StartedAt=AGORA - timedelta(hours=2),
            ExpiresAtLegado=AGORA - timedelta(hours=1),
            LastActivityAt=AGORA - timedelta(minutes=5),
        )
    )

    sessao = repositorio.get_by_id("session-legada-curta")

    assert sessao.is_active(AGORA) is True
    assert sessao.is_expired(AGORA) is False
    assert repositorio.revoke_active_by_user("user-001", AGORA, "password_reset") == 1


@pytest.mark.parametrize("Builder", BUILDERS)
def test_ExpiresAtLegadoAlemDoTetoNaoProlongaASessao(
    Builder: Callable[[], object],
) -> None:
    # started_at 00:00, expires_at legado 30 horas a frente (sessao confirmada muitas
    # vezes no modelo antigo), atividade recente, agora 12:00. O teto derivado e 12:00.
    repositorio = Builder()
    started_at = AGORA - timedelta(seconds=43200)
    repositorio.save(
        _sessao_legada(
            SessionId="session-legada-inflada",
            StartedAt=started_at,
            ExpiresAtLegado=started_at + timedelta(hours=30),
            LastActivityAt=AGORA - timedelta(seconds=10),
        )
    )

    sessao = repositorio.get_by_id("session-legada-inflada")

    assert sessao.is_expired(AGORA) is True
    assert sessao.is_active(AGORA) is False
    assert repositorio.revoke_active_by_user("user-001", AGORA, "password_reset") == 0


BORDAS = [
    # (segundos desde o inicio, segundos desde a atividade, sessao ainda viva?)
    pytest.param(3 * 3600, 1799, True, id="inatividade-1799-viva"),
    pytest.param(3 * 3600, 1800, False, id="inatividade-1800-encerrada"),
    pytest.param(43199, 10, True, id="teto-43199-viva"),
    pytest.param(43200, 10, False, id="teto-43200-encerrada"),
]


@pytest.mark.parametrize("Builder", BUILDERS)
@pytest.mark.parametrize(("DesdeInicio", "DesdeAtividade", "Viva"), BORDAS)
def test_RevogacaoPorUsuarioSoAlcancaSessaoAindaVivaNasMesmasBordas(
    Builder: Callable[[], object],
    DesdeInicio: int,
    DesdeAtividade: int,
    Viva: bool,
) -> None:
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-borda",
            StartedAt=AGORA - timedelta(seconds=DesdeInicio),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(seconds=DesdeAtividade),
        )
    )

    assert repositorio.revoke_active_by_user("user-001", AGORA, "password_reset") == (1 if Viva else 0)
    assert repositorio.get_by_id("session-borda").status == (
        SessionStatus.REVOKED if Viva else SessionStatus.ACTIVE
    )


@pytest.mark.parametrize("Builder", BUILDERS)
def test_RevogacaoPorDispositivoSegueAMesmaRegraTemporal(
    Builder: Callable[[], object],
) -> None:
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-device-inativa",
            StartedAt=AGORA - timedelta(hours=2),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(hours=1, minutes=40),
            DeviceId="device-001",
        )
    )
    repositorio.save(
        _sessao_legada(
            SessionId="session-device-viva",
            StartedAt=AGORA - timedelta(hours=2),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(minutes=10),
            DeviceId="device-001",
        )
    )

    assert repositorio.revoke_active_by_device("device-001", AGORA, "device_revoked") == 1
    assert repositorio.get_by_id("session-device-inativa").status == SessionStatus.ACTIVE
    assert repositorio.get_by_id("session-device-viva").status == SessionStatus.REVOKED


@pytest.mark.parametrize("Builder", BUILDERS)
@pytest.mark.parametrize(("DesdeInicio", "DesdeAtividade", "Viva"), BORDAS)
def test_MarkExpiredIfDueTemAsMesmasBordasNosDoisRepositories(
    Builder: Callable[[], object],
    DesdeInicio: int,
    DesdeAtividade: int,
    Viva: bool,
) -> None:
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-borda",
            StartedAt=AGORA - timedelta(seconds=DesdeInicio),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(seconds=DesdeAtividade),
        )
    )

    assert repositorio.mark_expired_if_due("session-borda", AGORA) is not Viva

    sessao = repositorio.get_by_id("session-borda")

    if Viva:
        assert sessao.status == SessionStatus.ACTIVE
    else:
        assert (sessao.status, sessao.end_reason, sessao.ended_at) == (SessionStatus.EXPIRED, "expired", AGORA)


@pytest.mark.parametrize("Builder", BUILDERS)
@pytest.mark.parametrize(
    ("Encerrar", "Status"),
    [
        pytest.param(lambda r: r.revoke("session-x", "admin"), SessionStatus.REVOKED, id="revogada"),
        pytest.param(lambda r: r.mark_compromised("session-x", "reuse"), SessionStatus.COMPROMISED, id="comprometida"),
        pytest.param(lambda r: r.mark_logged_out("session-x", "logout"), SessionStatus.LOGGED_OUT, id="logout"),
        pytest.param(
            lambda r: r.mark_expired_if_due("session-x", AGORA + timedelta(seconds=1800)),
            SessionStatus.EXPIRED,
            id="expirada",
        ),
    ],
)
def test_SessaoEncerradaNaoEExpiradaDeNovoNemRecebeAtividade(
    Builder: Callable[[], object],
    Encerrar,
    Status: SessionStatus,
) -> None:
    repositorio = Builder()
    repositorio.save(Session.create(session_id="session-x", user_id="user-001", started_at=AGORA))

    assert Encerrar(repositorio) is True
    # Muito alem de qualquer janela: o tempo nao reclassifica o status nem expira duas vezes.
    assert repositorio.mark_expired_if_due("session-x", AGORA + timedelta(days=2)) is False
    assert repositorio.update_last_activity("session-x", AGORA + timedelta(minutes=5)) is False

    sessao = repositorio.get_by_id("session-x")

    assert (sessao.status, sessao.last_activity_at) == (Status, AGORA)


@pytest.mark.parametrize("Builder", BUILDERS)
def test_UpdateLastActivityTemAMesmaTabelaDeVerdadeNosDoisRepositories(
    Builder: Callable[[], object],
) -> None:
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-atividade",
            StartedAt=AGORA - timedelta(hours=1),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(minutes=10),
        )
    )
    t2 = AGORA
    t1 = AGORA - timedelta(minutes=5)

    assert repositorio.update_last_activity("session-atividade", t2) is True
    assert repositorio.update_last_activity("session-atividade", t1) is False
    assert repositorio.update_last_activity("session-atividade", t2) is False
    assert repositorio.get_by_id("session-atividade").last_activity_at == t2
    assert repositorio.update_last_activity("session-inexistente", t2) is False
