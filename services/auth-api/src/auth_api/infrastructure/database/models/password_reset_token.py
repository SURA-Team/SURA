"""Modelo SQLAlchemy de token de reset de senha persistido por hash."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.password_reset_token import (
    PasswordResetToken,
    PasswordResetTokenStatus,
)
from auth_api.infrastructure.database.base import Base


class PasswordResetTokenModel(Base):
    """Tabela de tokens de reset de senha do auth-api."""

    __tablename__ = "password_reset_tokens"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'USED', 'EXPIRED', 'REVOKED')",
            name="ck_password_reset_tokens_status",
        ),
    )

    reset_token_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=PasswordResetTokenStatus.ACTIVE.value,
        index=True,
    )
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    @classmethod
    def create(cls, reset_token: PasswordResetToken) -> PasswordResetTokenModel:
        return cls(
            reset_token_id=reset_token.reset_token_id,
            user_id=reset_token.user_id,
            token_hash=reset_token.token_hash,
            status=reset_token.status.value,
            requested_at=reset_token.requested_at,
            expires_at=reset_token.expires_at,
            used_at=reset_token.used_at,
            revoked_at=reset_token.revoked_at,
            revoked_reason=reset_token.revoked_reason,
            attempt_count=reset_token.attempt_count,
            created_at=reset_token.created_at,
            updated_at=reset_token.updated_at,
        )

    def update_from_domain(self, reset_token: PasswordResetToken) -> None:
        self.user_id = reset_token.user_id
        self.token_hash = reset_token.token_hash
        self.status = reset_token.status.value
        self.requested_at = reset_token.requested_at
        self.expires_at = reset_token.expires_at
        self.used_at = reset_token.used_at
        self.revoked_at = reset_token.revoked_at
        self.revoked_reason = reset_token.revoked_reason
        self.attempt_count = reset_token.attempt_count
        self.created_at = reset_token.created_at
        self.updated_at = reset_token.updated_at

    def to_domain(self) -> PasswordResetToken:
        return PasswordResetToken(
            reset_token_id=self.reset_token_id,
            user_id=self.user_id,
            token_hash=self.token_hash,
            requested_at=_ensure_aware_utc(self.requested_at),
            expires_at=_ensure_aware_utc(self.expires_at),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            status=PasswordResetTokenStatus(self.status),
            used_at=_ensure_optional_aware_utc(self.used_at),
            revoked_at=_ensure_optional_aware_utc(self.revoked_at),
            revoked_reason=self.revoked_reason,
            attempt_count=self.attempt_count,
        )


def _ensure_optional_aware_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None

    return _ensure_aware_utc(value)


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)
