"""Port de persistencia de dispositivos."""

from __future__ import annotations

from typing import Protocol

from auth_api.domain.device import Device


class DeviceRepository(Protocol):
    """Contrato esperado para persistencia de dispositivos dos usuarios."""

    def save(self, device: Device) -> None: ...

    def get_by_id(self, device_id: str) -> Device | None: ...

    def get_by_user_and_identifier(
        self,
        user_id: str,
        device_identifier: str,
    ) -> Device | None: ...
