"""Modelo SQLAlchemy da senha temporaria do convite (TASK-AUTH-037)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.temporary_password import TemporaryPassword
from auth_api.infrastructure.database.base import Base


class TemporaryPasswordModel(Base):
    """Uma linha por emissao; a vigente e a unica com `invalidated_at` nulo."""

    __tablename__ = "temporary_passwords"
    __table_args__ = (
        UniqueConstraint("user_id", "idempotency_key", name="uq_temporary_passwords_user_key"),
    )

    temporary_password_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    invalidated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    invalidation_reason: Mapped[str | None] = mapped_column(String(64), nullable=True)

    @classmethod
    def create(cls, temporary_password: TemporaryPassword) -> TemporaryPasswordModel:
        return cls(
            temporary_password_id=temporary_password.temporary_password_id,
            user_id=temporary_password.user_id,
            password_hash=temporary_password.password_hash,
            idempotency_key=temporary_password.idempotency_key,
            issued_at=temporary_password.issued_at,
            expires_at=temporary_password.expires_at,
            invalidated_at=temporary_password.invalidated_at,
            invalidation_reason=temporary_password.invalidation_reason,
        )

    def to_domain(self) -> TemporaryPassword:
        return TemporaryPassword(
            temporary_password_id=self.temporary_password_id,
            user_id=self.user_id,
            password_hash=self.password_hash,
            idempotency_key=self.idempotency_key,
            issued_at=_aware_utc(self.issued_at),
            expires_at=_aware_utc(self.expires_at),
            invalidated_at=_aware_utc(self.invalidated_at) if self.invalidated_at else None,
            invalidation_reason=self.invalidation_reason,
        )


def _aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)
