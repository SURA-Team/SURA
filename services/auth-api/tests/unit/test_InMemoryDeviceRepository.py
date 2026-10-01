from __future__ import annotations

import pytest

from auth_api.domain.device import Device
from auth_api.infrastructure.repositories import InMemoryDeviceRepository


def test_SaveEBuscasRetornamCopiaDoDispositivo() -> None:
    repository = InMemoryDeviceRepository()
    device = Device.create(device_id="device-001", user_id="user-001", device_identifier="abc")

    repository.save(device)
    por_id = repository.get_by_id("device-001")
    por_usuario = repository.get_by_user_and_identifier("user-001", "abc")

    assert por_id == device
    assert por_usuario == device
    assert por_id is not device


def test_BuscaPorIdentificadorEhIsoladaPorUsuario() -> None:
    repository = InMemoryDeviceRepository()
    repository.save(Device.create(device_id="device-001", user_id="user-001", device_identifier="abc"))

    assert repository.get_by_user_and_identifier("user-002", "abc") is None
    assert repository.get_by_user_and_identifier("user-001", "outro") is None


def test_SaveRejeitaIdentificadorDuplicadoParaOMesmoUsuario() -> None:
    repository = InMemoryDeviceRepository()
    repository.save(Device.create(device_id="device-001", user_id="user-001", device_identifier="abc"))

    with pytest.raises(ValueError):
        repository.save(
            Device.create(device_id="device-002", user_id="user-001", device_identifier="abc")
        )
