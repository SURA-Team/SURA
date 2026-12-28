"""Entidade de dominio para o dispositivo que recebe refresh tokens.

O identificador de dispositivo e um valor opaco e aleatorio gerado pelo aplicativo
no primeiro uso. O backend apenas o guarda e compara: nao o interpreta nem deriva
dado dele (ADR-005, TASK-AUTH-016).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

DEVICE_IDENTIFIER_MAX_LENGTH = 255


@dataclass(slots=True)
class Device:
    """Dispositivo de um usuario, ao qual sessoes e refresh tokens sao vinculados."""

    device_id: str
    user_id: str
    device_identifier: str
    first_seen_at: datetime
    last_seen_at: datetime
    created_at: datetime
    updated_at: datetime
    revoked_at: datetime | None = None
    revocation_reason: str | None = None

    @classmethod
    def create(
        cls,
        *,
        device_id: str,
        user_id: str,
        device_identifier: str,
        seen_at: datetime | None = None,
    ) -> Device:
        """Registra um dispositivo novo e ativo para o usuario."""

        if not device_identifier:
            raise ValueError("O identificador de dispositivo nao pode ser vazio.")

        if len(device_identifier) > DEVICE_IDENTIFIER_MAX_LENGTH:
            raise ValueError("O identificador de dispositivo excede o tamanho maximo.")

        current_time = seen_at or datetime.now(UTC)

        return cls(
            device_id=device_id,
            user_id=user_id,
            device_identifier=device_identifier,
            first_seen_at=current_time,
            last_seen_at=current_time,
            created_at=current_time,
            updated_at=current_time,
        )

    def is_revoked(self) -> bool:
        """Indica se o dispositivo foi revogado e nao pode renovar o acesso."""

        return self.revoked_at is not None

    def revoke(self, *, at: datetime | None = None, reason: str | None = None) -> None:
        """Revoga o dispositivo; a renovacao por refresh token passa a ser negada."""

        current_time = at or datetime.now(UTC)
        self.revoked_at = current_time
        self.revocation_reason = reason or "revoked"
        self.updated_at = current_time

    def register_login(self, *, at: datetime | None = None) -> None:
        """Registra um login com senha no dispositivo.

        Pelo ADR-005, a revogacao do dispositivo volta a exigir a senha; um novo
        login com senha, portanto, reativa o dispositivo.
        """

        current_time = at or datetime.now(UTC)
        self.last_seen_at = current_time
        self.revoked_at = None
        self.revocation_reason = None
        self.updated_at = current_time
