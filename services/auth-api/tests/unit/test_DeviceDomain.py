from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from auth_api.domain.device import DEVICE_IDENTIFIER_MAX_LENGTH, Device
from auth_api.domain.refresh_token import RefreshToken
from auth_api.domain.session import Session


def test_CreateRegistraDispositivoAtivoComIdentificadorOpaco() -> None:
    # TASK-AUTH-016: o identificador e guardado como recebido, sem interpretacao.
    instante = datetime(2026, 9, 30, 12, 0, tzinfo=UTC)

    device = Device.create(
        device_id="device-001",
        user_id="user-001",
        device_identifier="c0ffee-aleatorio",
        seen_at=instante,
    )

    assert device.device_identifier == "c0ffee-aleatorio"
    assert device.first_seen_at == instante
    assert device.last_seen_at == instante
    assert device.is_revoked() is False


@pytest.mark.parametrize("identificador", ["", "x" * (DEVICE_IDENTIFIER_MAX_LENGTH + 1)])
def test_CreateRejeitaIdentificadorVazioOuLongoDemais(identificador: str) -> None:
    with pytest.raises(ValueError):
        Device.create(device_id="device-001", user_id="user-001", device_identifier=identificador)


def test_RevokeMarcaDispositivoComoRevogado() -> None:
    device = Device.create(device_id="device-001", user_id="user-001", device_identifier="abc")
    instante = datetime(2026, 9, 30, 13, 0, tzinfo=UTC)

    device.revoke(at=instante, reason="device_revoked")

    assert device.is_revoked() is True
    assert device.revoked_at == instante
    assert device.revocation_reason == "device_revoked"


def test_RegisterLoginReativaDispositivoRevogado() -> None:
    # ADR-005: a revogacao volta a exigir a senha; o login com senha reativa o dispositivo.
    inicio = datetime(2026, 9, 30, 12, 0, tzinfo=UTC)
    device = Device.create(
        device_id="device-001",
        user_id="user-001",
        device_identifier="abc",
        seen_at=inicio,
    )
    device.revoke(at=inicio + timedelta(hours=1))

    device.register_login(at=inicio + timedelta(hours=2))

    assert device.is_revoked() is False
    assert device.revocation_reason is None
    assert device.last_seen_at == inicio + timedelta(hours=2)
    assert device.first_seen_at == inicio


def test_SessaoERefreshTokenGuardamODispositivo() -> None:
    session = Session.create(session_id="session-001", user_id="user-001", device_id="device-001")
    refresh_token = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id="user-001",
        session_id="session-001",
        token_hash="hash",
        device_id="device-001",
    )

    assert session.device_id == "device-001"
    assert refresh_token.device_id == "device-001"
