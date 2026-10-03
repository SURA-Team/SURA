from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool

from auth_api.domain.device import Device
from auth_api.domain.refresh_token import RefreshToken
from auth_api.domain.session import Session
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    PostgresDeviceRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
)


def test_SaveEGetRetornamDispositivoPersistido() -> None:
    repositories = _build_repositories()
    device = _create_device()

    repositories["devices"].save(device)

    assert repositories["devices"].get_by_id("device-001") == device
    assert repositories["devices"].get_by_user_and_identifier("user-001", "abc") == device
    assert repositories["devices"].get_by_user_and_identifier("user-001", "outro") is None


def test_SaveAtualizaRevogacaoEReativacao() -> None:
    repositories = _build_repositories()
    device = _create_device()
    repositories["devices"].save(device)
    revogado_em = device.first_seen_at + timedelta(hours=1)

    device.revoke(at=revogado_em, reason="device_revoked")
    repositories["devices"].save(device)
    persistido = repositories["devices"].get_by_id("device-001")

    assert persistido is not None
    assert persistido.revoked_at == revogado_em
    assert persistido.revocation_reason == "device_revoked"

    device.register_login(at=revogado_em + timedelta(hours=1))
    repositories["devices"].save(device)
    reativado = repositories["devices"].get_by_id("device-001")

    assert reativado is not None
    assert reativado.is_revoked() is False


def test_IdentificadorDuplicadoParaOMesmoUsuarioViolaUnicidade() -> None:
    repositories = _build_repositories()
    repositories["devices"].save(_create_device())

    with pytest.raises(IntegrityError):
        repositories["devices"].save(_create_device(DeviceId="device-002"))


def test_SessaoERefreshTokenPersistemODispositivo() -> None:
    # TASK-AUTH-016: sessao e refresh token ficam vinculados ao dispositivo.
    repositories = _build_repositories()
    repositories["devices"].save(_create_device())
    session = Session.create(
        session_id="session-001",
        user_id="user-001",
        started_at=datetime.now(UTC),
        device_id="device-001",
    )
    repositories["sessions"].save(session)
    repositories["refresh_tokens"].save(
        RefreshToken.create(
            refresh_token_id="rt-001",
            user_id="user-001",
            session_id="session-001",
            token_hash="hash-001",
            device_id="device-001",
        )
    )

    persisted_session = repositories["sessions"].get_by_id("session-001")
    persisted_token = repositories["refresh_tokens"].find_by_hash("hash-001")

    assert persisted_session is not None
    assert persisted_session.device_id == "device-001"
    assert persisted_token is not None
    assert persisted_token.device_id == "device-001"


def test_RevogacaoPorDispositivoAlcancaSoAsSessoesETokensDele() -> None:
    # TASK-AUTH-016: a revogacao por dispositivo nao afeta outro dispositivo do usuario.
    repositories = _build_repositories()
    repositories["devices"].save(_create_device())
    outro = Device.create(
        device_id="device-002",
        user_id="user-001",
        device_identifier="def",
        seen_at=datetime(2026, 9, 30, 12, 0, tzinfo=UTC),
    )
    repositories["devices"].save(outro)
    agora = datetime.now(UTC)

    for indice, device_id in enumerate(("device-001", "device-002"), start=1):
        repositories["sessions"].save(
            Session.create(
                session_id=f"session-00{indice}",
                user_id="user-001",
                started_at=agora,
                device_id=device_id,
            )
        )
        repositories["refresh_tokens"].save(
            RefreshToken.create(
                refresh_token_id=f"rt-00{indice}",
                user_id="user-001",
                session_id=f"session-00{indice}",
                token_hash=f"hash-00{indice}",
                issued_at=agora,
                device_id=device_id,
            )
        )

    revogado_em = agora + timedelta(minutes=1)

    assert repositories["sessions"].revoke_active_by_device("device-001", revogado_em, "teste") == 1
    assert repositories["refresh_tokens"].revoke_active_by_device("device-001", revogado_em, "teste") == 1
    assert repositories["refresh_tokens"].find_active_by_hash("hash-001") is None
    assert repositories["refresh_tokens"].find_active_by_hash("hash-002") is not None
    assert repositories["sessions"].get_active_by_id("session-001") is None
    assert repositories["sessions"].get_active_by_id("session-002") is not None


def _build_repositories() -> dict[str, object]:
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
    return {
        "devices": PostgresDeviceRepository(session_factory),
        "sessions": PostgresSessionRepository(session_factory),
        "refresh_tokens": PostgresRefreshTokenRepository(session_factory),
    }


def _create_device(DeviceId: str = "device-001") -> Device:
    return Device.create(
        device_id=DeviceId,
        user_id="user-001",
        device_identifier="abc",
        seen_at=datetime(2026, 9, 30, 12, 0, tzinfo=UTC),
    )
