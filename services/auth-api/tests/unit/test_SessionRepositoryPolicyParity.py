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

    assert sessao is not None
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

    assert sessao is not None
    assert sessao.is_expired(AGORA) is True
    assert sessao.is_active(AGORA) is False
    assert repositorio.revoke_active_by_user("user-001", AGORA, "password_reset") == 0


@pytest.mark.parametrize("Builder", BUILDERS)
def test_RevogacaoIgnoraSessaoJaMortaPorInatividade(
    Builder: Callable[[], object],
) -> None:
    # started_at 08:00, atividade 08:20, agora 10:00: morreu as 08:50 por inatividade,
    # embora o teto de 20:00 ainda nao tenha sido atingido.
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-inativa",
            StartedAt=AGORA - timedelta(hours=2),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(hours=1, minutes=40),
            DeviceId=None,
        )
    )

    assert repositorio.revoke_active_by_user("user-001", AGORA, "password_reset") == 0
    assert repositorio.get_by_id("session-inativa").status == SessionStatus.ACTIVE


@pytest.mark.parametrize("Builder", BUILDERS)
def test_RevogacaoAlcancaSessaoComAtividadeRecente(
    Builder: Callable[[], object],
) -> None:
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-viva",
            StartedAt=AGORA - timedelta(hours=2),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(minutes=10),
        )
    )

    assert repositorio.revoke_active_by_user("user-001", AGORA, "password_reset") == 1
    assert repositorio.get_by_id("session-viva").status == SessionStatus.REVOKED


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
@pytest.mark.parametrize(
    ("Segundos", "EsperaAtiva"),
    [(1799, True), (1800, False)],
)
def test_BordaDeInatividadeEIdenticaNosDoisRepositories(
    Builder: Callable[[], object],
    Segundos: int,
    EsperaAtiva: bool,
) -> None:
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-borda-inatividade",
            StartedAt=AGORA - timedelta(hours=3),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(seconds=Segundos),
        )
    )

    revogadas = repositorio.revoke_active_by_user("user-001", AGORA, "password_reset")

    assert revogadas == (1 if EsperaAtiva else 0)


@pytest.mark.parametrize("Builder", BUILDERS)
@pytest.mark.parametrize(
    ("Segundos", "EsperaAtiva"),
    [(43199, True), (43200, False)],
)
def test_BordaDoTetoAbsolutoEIdenticaNosDoisRepositories(
    Builder: Callable[[], object],
    Segundos: int,
    EsperaAtiva: bool,
) -> None:
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-borda-teto",
            StartedAt=AGORA - timedelta(seconds=Segundos),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(seconds=10),
        )
    )

    revogadas = repositorio.revoke_active_by_user("user-001", AGORA, "password_reset")

    assert revogadas == (1 if EsperaAtiva else 0)


@pytest.mark.parametrize("Builder", BUILDERS)
@pytest.mark.parametrize(
    ("SegundosDesdeAtividade", "SegundosDesdeInicio", "EsperaExpirar"),
    [
        (1799, 3600, False),
        (1800, 3600, True),
        (10, 43199, False),
        (10, 43200, True),
    ],
)
def test_MarkExpiredIfDueTemAsMesmasBordasNosDoisRepositories(
    Builder: Callable[[], object],
    SegundosDesdeAtividade: int,
    SegundosDesdeInicio: int,
    EsperaExpirar: bool,
) -> None:
    repositorio = Builder()
    repositorio.save(
        _sessao_legada(
            SessionId="session-borda",
            StartedAt=AGORA - timedelta(seconds=SegundosDesdeInicio),
            ExpiresAtLegado=AGORA + timedelta(hours=10),
            LastActivityAt=AGORA - timedelta(seconds=SegundosDesdeAtividade),
        )
    )

    assert repositorio.mark_expired_if_due("session-borda", AGORA) is EsperaExpirar
    assert repositorio.get_by_id("session-borda").status == (
        SessionStatus.EXPIRED if EsperaExpirar else SessionStatus.ACTIVE
    )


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

    repositorio.mark_logged_out("session-atividade", "logout")

    assert repositorio.update_last_activity("session-atividade", t2 + timedelta(minutes=1)) is False
    assert repositorio.get_by_id("session-atividade").last_activity_at == t2
