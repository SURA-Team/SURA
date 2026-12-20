"""Entidade de dominio para refresh token persistido por hash."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum


class RefreshTokenStatus(str, Enum):
    """Estados possiveis de um refresh token."""

    ACTIVE = "ACTIVE"
    ROTATED = "ROTATED"
    REVOKED = "REVOKED"
    EXPIRED = "EXPIRED"
    REUSED = "REUSED"


@dataclass(slots=True)
class RefreshToken:
    """Representa o registro persistivel de um refresh token."""

    refresh_token_id: str
    user_id: str
    session_id: str
    token_hash: str = field(repr=False)
    issued_at: datetime
    expires_at: datetime
    created_at: datetime
    updated_at: datetime
    status: RefreshTokenStatus = RefreshTokenStatus.ACTIVE
    revoked_at: datetime | None = None
    replaced_by_token_id: str | None = None
    reuse_detected_at: datetime | None = None
    user_roles: tuple[str, ...] = field(default_factory=tuple)
    device_id: str | None = None

    @classmethod
    def create(
        cls,
        *,
        refresh_token_id: str,
        user_id: str,
        session_id: str,
        token_hash: str,
        issued_at: datetime | None = None,
        refresh_token_ttl_seconds: int = 604800,
        user_roles: tuple[str, ...] = (),
        device_id: str | None = None,
    ) -> RefreshToken:
        """Cria um registro de refresh token sem armazenar o token bruto."""

        current_time = issued_at or datetime.now(UTC)

        return cls(
            refresh_token_id=refresh_token_id,
            user_id=user_id,
            session_id=session_id,
            token_hash=token_hash,
            issued_at=current_time,
            expires_at=current_time + timedelta(seconds=refresh_token_ttl_seconds),
            created_at=current_time,
            updated_at=current_time,
            user_roles=tuple(user_roles),
            device_id=device_id,
        )

    def is_active(self, current_time: datetime | None = None) -> bool:
        """Indica se o refresh token ainda pode participar do fluxo de refresh."""

        return self.status == RefreshTokenStatus.ACTIVE and not self.is_expired(current_time)

    def is_expired(self, current_time: datetime | None = None) -> bool:
        """Indica se o refresh token expirou pelo status ou pelo horario limite."""

        now = current_time or datetime.now(UTC)

        return self.status == RefreshTokenStatus.EXPIRED or now >= self.expires_at

    def mark_rotated(self, *, replaced_by_token_id: str, rotated_at: datetime | None = None) -> None:
        """Marca o token como substituido por outro token."""

        current_time = rotated_at or datetime.now(UTC)
        self.status = RefreshTokenStatus.ROTATED
        self.replaced_by_token_id = replaced_by_token_id
        self.updated_at = current_time

    def mark_revoked(self, *, revoked_at: datetime | None = None) -> None:
        """Marca o token como revogado."""

        current_time = revoked_at or datetime.now(UTC)
        self.status = RefreshTokenStatus.REVOKED
        self.revoked_at = current_time
        self.updated_at = current_time

    def mark_reused(self, *, reused_at: datetime | None = None) -> None:
        """Marca o token como reutilizado apos rotacao ou revogacao."""

        current_time = reused_at or datetime.now(UTC)
        self.status = RefreshTokenStatus.REUSED
        self.reuse_detected_at = current_time
        self.updated_at = current_time
