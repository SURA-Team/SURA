"""Modelo SQLAlchemy da solicitacao de recuperacao de senha (TASK-AUTH-027)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.password_reset_request import (
    PasswordResetCodeStatus,
    PasswordResetRequest,
    PasswordResetTokenStatus,
)
from auth_api.infrastructure.database.base import Base


class PasswordResetRequestModel(Base):
    """Tabela das solicitacoes de recuperacao: codigo e `resetToken` so por hash."""

    __tablename__ = "password_reset_requests"
    __table_args__ = (
        CheckConstraint(
            "code_status IN ('ACTIVE', 'USED', 'REVOKED', 'ATTEMPTS_EXCEEDED')",
            name="ck_password_reset_requests_code_status",
        ),
        CheckConstraint(
            "reset_token_status IS NULL OR reset_token_status IN ('ACTIVE', 'USED', 'REVOKED')",
            name="ck_password_reset_requests_reset_token_status",
        ),
        Index("ix_password_reset_requests_user_id_requested_at", "user_id", "requested_at"),
    )

    request_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    code_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=PasswordResetCodeStatus.ACTIVE.value,
    )
    code_attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    code_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    code_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reset_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True)
    reset_token_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reset_token_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    reset_token_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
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

    def __repr__(self) -> str:
        return (
            f"PasswordResetRequestModel(request_id={self.request_id!r}, "
            f"user_id={self.user_id!r}, code_status={self.code_status!r}, "
            f"reset_token_status={self.reset_token_status!r})"
        )

    @classmethod
    def create(cls, reset_request: PasswordResetRequest) -> PasswordResetRequestModel:
        model = cls(request_id=reset_request.request_id)
        model.update_from_domain(reset_request)

        return model

    def update_from_domain(self, reset_request: PasswordResetRequest) -> None:
        self.user_id = reset_request.user_id
        self.code_hash = reset_request.code_hash
        self.code_status = reset_request.code_status.value
        self.code_attempt_count = reset_request.code_attempt_count
        self.code_expires_at = reset_request.code_expires_at
        self.code_verified_at = reset_request.code_verified_at
        self.reset_token_hash = reset_request.reset_token_hash
        self.reset_token_status = (
            reset_request.reset_token_status.value
            if reset_request.reset_token_status is not None
            else None
        )
        self.reset_token_expires_at = reset_request.reset_token_expires_at
        self.reset_token_used_at = reset_request.reset_token_used_at
        self.requested_at = reset_request.requested_at
        self.revoked_at = reset_request.revoked_at
        self.revoked_reason = reset_request.revoked_reason
        self.created_at = reset_request.created_at
        self.updated_at = reset_request.updated_at

    def to_domain(self) -> PasswordResetRequest:
        return PasswordResetRequest(
            request_id=self.request_id,
            user_id=self.user_id,
            code_hash=self.code_hash,
            code_expires_at=_ensure_aware_utc(self.code_expires_at),
            requested_at=_ensure_aware_utc(self.requested_at),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            code_status=PasswordResetCodeStatus(self.code_status),
            code_attempt_count=self.code_attempt_count,
            code_verified_at=_ensure_optional_aware_utc(self.code_verified_at),
            reset_token_hash=self.reset_token_hash,
            reset_token_status=(
                PasswordResetTokenStatus(self.reset_token_status)
                if self.reset_token_status is not None
                else None
            ),
            reset_token_expires_at=_ensure_optional_aware_utc(self.reset_token_expires_at),
            reset_token_used_at=_ensure_optional_aware_utc(self.reset_token_used_at),
            revoked_at=_ensure_optional_aware_utc(self.revoked_at),
            revoked_reason=self.revoked_reason,
        )


def _ensure_optional_aware_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None

    return _ensure_aware_utc(value)


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)
