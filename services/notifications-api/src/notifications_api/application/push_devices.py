"""Registro e remocao do aparelho para push (SPEC-040, T046; D9 e ADR-060, itens 4 e 5).

Um registro por aparelho, com o SHA-256 do `deviceIdentifier` (ADR-005) e o token nativo.
O mesmo aparelho com outra pessoa, ou o mesmo token em outro aparelho, substitui o
anterior. O registro vence 7 dias depois da ultima chamada. A remocao so apaga o registro
de quem pede; o de outra pessoa, ou inexistente, fica como esta, sem revelar nada.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from notifications_api.application.ports.repositories import (
    RegisteredDevice,
    UnitOfWork,
)


def sha256_hex(value: str) -> str:
    """Resumo SHA-256 em hexadecimal; o valor bruto nao e gravado."""

    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True, slots=True)
class PushDeviceCommand:
    device_identifier: str
    platform: str
    push_token: str


class PushDevices:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        clock: Callable[[], datetime],
        ttl_days: int,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock
        self._ttl = timedelta(days=ttl_days)

    def register(self, user_id: str, command: PushDeviceCommand) -> None:
        """Grava ou renova o registro do aparelho para `user_id`."""

        now = self._clock()
        with self._unit_of_work() as repositories:
            repositories.devices.register(
                RegisteredDevice(
                    id=uuid.uuid4(),
                    device_key=sha256_hex(command.device_identifier),
                    user_id=user_id,
                    platform=command.platform,
                    push_token=command.push_token,
                    push_token_hash=sha256_hex(command.push_token),
                    registered_at=now,
                    expires_at=now + self._ttl,
                )
            )

    def remove(self, user_id: str, device_identifier: str) -> None:
        """Apaga o registro do aparelho, so se for de `user_id`."""

        with self._unit_of_work() as repositories:
            repositories.devices.remove(sha256_hex(device_identifier), user_id)
