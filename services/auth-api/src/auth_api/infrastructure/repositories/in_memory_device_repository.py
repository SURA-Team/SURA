"""Repositorio in-memory de dispositivos."""

from __future__ import annotations

from copy import deepcopy
from threading import RLock

from auth_api.domain.device import Device


class InMemoryDeviceRepository:
    """Persistencia em memoria de dispositivos para desenvolvimento e testes."""

    def __init__(self) -> None:
        self._devices_by_id: dict[str, Device] = {}
        self._lock = RLock()

    def save(self, device: Device) -> None:
        """Salva ou substitui um dispositivo por id."""

        with self._lock:
            for existing in self._devices_by_id.values():
                if (
                    existing.device_id != device.device_id
                    and existing.user_id == device.user_id
                    and existing.device_identifier == device.device_identifier
                ):
                    raise ValueError("Dispositivo ja registrado para o usuario.")

            self._devices_by_id[device.device_id] = deepcopy(device)

    def get_by_id(self, device_id: str) -> Device | None:
        """Busca um dispositivo pelo identificador interno."""

        with self._lock:
            device = self._devices_by_id.get(device_id)

            return deepcopy(device) if device is not None else None

    def get_by_user_and_identifier(
        self,
        user_id: str,
        device_identifier: str,
    ) -> Device | None:
        """Busca o dispositivo de um usuario pelo identificador enviado pelo cliente."""

        with self._lock:
            for device in self._devices_by_id.values():
                if device.user_id == user_id and device.device_identifier == device_identifier:
                    return deepcopy(device)

            return None
