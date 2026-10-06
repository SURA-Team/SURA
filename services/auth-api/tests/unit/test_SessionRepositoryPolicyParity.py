"""Regra temporal da sessao deslizante nos dois repositorios de sessao.

Cobre o que os testes de cada repositorio nao alcancam: o `expires_at` gravado antes da
TASK-AUTH-015 nao decide mais a validade, e as bordas em segundos da inatividade e do
teto valem igual em memoria (via `Session.is_active`) e no Postgres (via SQL).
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
BORDAS = [
    # (segundos desde o inicio, segundos desde a atividade, sessao ainda viva?)
    pytest.param(3 * 3600, 1799, True, id="inatividade-1799-viva"),
    pytest.param(3 * 3600, 1800, False, id="inatividade-1800-encerrada"),
    pytest.param(43199, 10, True, id="teto-43199-viva"),
    pytest.param(43200, 10, False, id="teto-43200-encerrada"),
]


def _sessao_legada(
    *,
    SessionId: str,
    StartedAt: datetime,
    ExpiresAtLegado: datetime,
    LastActivityAt: datetime,
    DeviceId: str | None = None,
) -> Session:
    """Monta uma sessao como as gravadas antes da TASK-AUTH-015, com `expires_at` explicito."""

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
@pytest.mark.parametrize(
    ("DesdeInicio", "ExpiresAtLegadoEmHoras", "DesdeAtividade", "Viva"),
    [
        # expires_at legado 1 h atras, mas o teto real e 20:00 e a inatividade nao completou.
        pytest.param(2 * 3600, -1, 300, True, id="legado-curto-nao-encerra"),
        # expires_at legado 30 h a frente (sessao muito confirmada no modelo antigo): o teto vale.
        pytest.param(43200, 30, 10, False, id="legado-inflado-nao-prolonga"),
    ],
)
def test_ExpiresAtLegadoNaoDecideMaisAValidade(
    Builder: Callable[[], object],
    DesdeInicio: int,
    ExpiresAtLegadoEmHoras: int,
    DesdeAtividade: int,
    Viva: bool,
) -> None:
    repositorio = Builder()
    started_at = AGORA - timedelta(seconds=DesdeInicio)
    repositorio.save(
        _sessao_legada(
            SessionId="session-legada",
            StartedAt=started_at,
            ExpiresAtLegado=started_at + timedelta(hours=ExpiresAtLegadoEmHoras),
            LastActivityAt=AGORA - timedelta(seconds=DesdeAtividade),
        )
    )

    sessao = repositorio.get_by_id("session-legada")

    assert sessao.is_active(AGORA) is Viva
    assert sessao.is_expired(AGORA) is not Viva
    assert repositorio.revoke_active_by_user("user-001", AGORA, "password_reset") == (1 if Viva else 0)


@pytest.mark.parametrize("Builder", BUILDERS)
@pytest.mark.parametrize(("DesdeInicio", "DesdeAtividade", "Viva"), BORDAS)
def test_BordasValemParaARevogacaoEParaAExpiracaoCondicional(
    Builder: Callable[[], object],
    DesdeInicio: int,
    DesdeAtividade: int,
    Viva: bool,
) -> None:
    repositorio = Builder()

    for session_id in ("session-revogada", "session-expirada"):
        repositorio.save(
            _sessao_legada(
                SessionId=session_id,
                StartedAt=AGORA - timedelta(seconds=DesdeInicio),
                ExpiresAtLegado=AGORA + timedelta(hours=10),
                LastActivityAt=AGORA - timedelta(seconds=DesdeAtividade),
            )
        )

    # A revogacao so alcanca sessao ainda viva; a expiracao condicional, so a ja vencida.
    assert repositorio.revoke_active_by_user("user-001", AGORA, "password_reset") == (2 if Viva else 0)
    assert repositorio.mark_expired_if_due("session-expirada", AGORA) is not Viva
    assert repositorio.get_by_id("session-revogada").status == (
        SessionStatus.REVOKED if Viva else SessionStatus.ACTIVE
    )

    expirada = repositorio.get_by_id("session-expirada")

    if not Viva:
        assert (expirada.status, expirada.end_reason, expirada.ended_at) == (
            SessionStatus.EXPIRED,
            "expired",
            AGORA,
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
@pytest.mark.parametrize(
    ("Encerrar", "Status"),
    [
        pytest.param(lambda r: r.revoke("session-x", "admin"), SessionStatus.REVOKED, id="revogada"),
        pytest.param(lambda r: r.mark_compromised("session-x", "reuse"), SessionStatus.COMPROMISED, id="comprometida"),
        pytest.param(lambda r: r.mark_logged_out("session-x", "logout"), SessionStatus.LOGGED_OUT, id="logout"),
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
