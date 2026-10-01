"""Modelo SQLAlchemy de refresh token persistido por hash."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.infrastructure.database.base import Base


class RefreshTokenModel(Base):
    """Tabela de refresh tokens do auth-api."""

    __tablename__ = "refresh_tokens"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'ROTATED', 'REVOKED', 'EXPIRED', 'REUSED')",
            name="ck_refresh_tokens_status",
        ),
    )

    refresh_token_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("sessions.session_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=RefreshTokenStatus.ACTIVE.value,
        index=True,
    )
    user_roles: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    device_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("devices.device_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by_token_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("refresh_tokens.refresh_token_id", ondelete="SET NULL"),
        nullable=True,
    )
    reuse_detected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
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
    def create(cls, refresh_token: RefreshToken) -> RefreshTokenModel:
        return cls(
            refresh_token_id=refresh_token.refresh_token_id,
            user_id=refresh_token.user_id,
            session_id=refresh_token.session_id,
            token_hash=refresh_token.token_hash,
            status=refresh_token.status.value,
            user_roles=list(refresh_token.user_roles),
            device_id=refresh_token.device_id,
            issued_at=refresh_token.issued_at,
            expires_at=refresh_token.expires_at,
            revoked_at=refresh_token.revoked_at,
            replaced_by_token_id=refresh_token.replaced_by_token_id,
            reuse_detected_at=refresh_token.reuse_detected_at,
            created_at=refresh_token.created_at,
            updated_at=refresh_token.updated_at,
        )

    def update_from_domain(self, refresh_token: RefreshToken) -> None:
        self.user_id = refresh_token.user_id
        self.session_id = refresh_token.session_id
        self.token_hash = refresh_token.token_hash
        self.status = refresh_token.status.value
        self.user_roles = list(refresh_token.user_roles)
        self.device_id = refresh_token.device_id
        self.issued_at = refresh_token.issued_at
        self.expires_at = refresh_token.expires_at
        self.revoked_at = refresh_token.revoked_at
        self.replaced_by_token_id = refresh_token.replaced_by_token_id
        self.reuse_detected_at = refresh_token.reuse_detected_at
        self.created_at = refresh_token.created_at
        self.updated_at = refresh_token.updated_at

    def normalized_roles(self) -> tuple[str, ...]:
        if not isinstance(self.user_roles, list):
            return ()

        return tuple(role for role in self.user_roles if isinstance(role, str))

    def to_domain(self) -> RefreshToken:
        return RefreshToken(
            refresh_token_id=self.refresh_token_id,
            user_id=self.user_id,
            session_id=self.session_id,
            token_hash=self.token_hash,
            issued_at=_ensure_aware_utc(self.issued_at),
            expires_at=_ensure_aware_utc(self.expires_at),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            status=RefreshTokenStatus(self.status),
            revoked_at=_ensure_optional_aware_utc(self.revoked_at),
            replaced_by_token_id=self.replaced_by_token_id,
            reuse_detected_at=_ensure_optional_aware_utc(self.reuse_detected_at),
            user_roles=self.normalized_roles(),
            device_id=self.device_id,
        )


def _ensure_optional_aware_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None

    return _ensure_aware_utc(value)


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)
