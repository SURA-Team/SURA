"""Entidade de dominio para token de reset de senha persistido por hash."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum


class PasswordResetTokenStatus(str, Enum):
    """Estados possiveis de um token de reset de senha."""

    ACTIVE = "ACTIVE"
    USED = "USED"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"


FINAL_STATUSES: frozenset[PasswordResetTokenStatus] = frozenset({
    PasswordResetTokenStatus.USED,
    PasswordResetTokenStatus.EXPIRED,
    PasswordResetTokenStatus.REVOKED,
})


@dataclass(slots=True)
class PasswordResetToken:
    """Representa um token de reset sem armazenar o valor bruto."""

    reset_token_id: str
    user_id: str
    token_hash: str = field(repr=False)
    requested_at: datetime
    expires_at: datetime
    created_at: datetime
    updated_at: datetime
    status: PasswordResetTokenStatus = PasswordResetTokenStatus.ACTIVE
    used_at: datetime | None = None
    revoked_at: datetime | None = None
    revoked_reason: str | None = None
    attempt_count: int = 0

    @classmethod
    def create(
        cls,
        *,
        reset_token_id: str,
        user_id: str,
        token_hash: str,
        requested_at: datetime | None = None,
        reset_token_ttl_seconds: int = 1800,
    ) -> PasswordResetToken:
        """Cria um registro novo de reset token sem receber token bruto."""

        current_time = requested_at or datetime.now(UTC)

        return cls(
            reset_token_id=reset_token_id,
            user_id=user_id,
            token_hash=token_hash,
            requested_at=current_time,
            expires_at=current_time + timedelta(seconds=reset_token_ttl_seconds),
            created_at=current_time,
            updated_at=current_time,
        )

    def is_active(self, current_time: datetime | None = None) -> bool:
        """Indica se o token ainda pode ser usado em fluxo futuro de reset."""

        return self.status == PasswordResetTokenStatus.ACTIVE and not self.is_expired(
            current_time
        )

    def is_expired(self, current_time: datetime | None = None) -> bool:
        """Indica se o token expirou por status ou por horario limite."""

        now = current_time or datetime.now(UTC)

        return self.status == PasswordResetTokenStatus.EXPIRED or now >= self.expires_at

    def mark_used(self, *, used_at: datetime | None = None) -> None:
        """Marca o token como usado. Nao sobrescreve estados finais."""

        if self.status in FINAL_STATUSES:
            return

        current_time = used_at or datetime.now(UTC)
        self.status = PasswordResetTokenStatus.USED
        self.used_at = current_time
        self.updated_at = current_time

    def mark_expired(self, *, expired_at: datetime | None = None) -> None:
        """Marca o token como expirado. Nao sobrescreve estados finais."""

        if self.status in FINAL_STATUSES:
            return

        current_time = expired_at or datetime.now(UTC)
        self.status = PasswordResetTokenStatus.EXPIRED
        self.updated_at = current_time

    def mark_revoked(self, *, revoked_at: datetime | None = None, reason: str | None = None) -> None:
        """Marca o token como revogado. Nao sobrescreve estados finais."""

        if self.status in FINAL_STATUSES:
            return

        current_time = revoked_at or datetime.now(UTC)
        self.status = PasswordResetTokenStatus.REVOKED
        self.revoked_at = current_time
        self.revoked_reason = reason
        self.updated_at = current_time

    def increment_attempt_count(self, *, attempted_at: datetime | None = None) -> None:
        """Incrementa contador de tentativas para validacoes futuras."""

        current_time = attempted_at or datetime.now(UTC)
        self.attempt_count += 1
        self.updated_at = current_time
