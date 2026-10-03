"""Modelo SQLAlchemy de sessao autenticada."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.session import Session, SessionStatus
from auth_api.infrastructure.database.base import Base


class SessionModel(Base):
    """Tabela de sessoes autenticadas do auth-api."""

    __tablename__ = "sessions"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'EXPIRED', 'REVOKED', 'COMPROMISED', 'LOGGED_OUT')",
            name="ck_sessions_status",
        ),
    )

    session_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default=SessionStatus.ACTIVE.value,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    activity_confirmation_required_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    device_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("devices.device_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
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
    def create(cls, session: Session) -> SessionModel:
        return cls(
            session_id=session.session_id,
            user_id=session.user_id,
            status=session.status.value,
            started_at=session.started_at,
            expires_at=session.expires_at,
            last_activity_at=session.last_activity_at,
            activity_confirmation_required_at=session.activity_confirmation_required_at,
            confirmed_at=session.confirmed_at,
            ended_at=session.ended_at,
            end_reason=session.end_reason,
            device_id=session.device_id,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    def update_from_domain(self, session: Session) -> None:
        self.user_id = session.user_id
        self.status = session.status.value
        self.started_at = session.started_at
        self.expires_at = session.expires_at
        self.last_activity_at = session.last_activity_at
        self.activity_confirmation_required_at = session.activity_confirmation_required_at
        self.confirmed_at = session.confirmed_at
        self.ended_at = session.ended_at
        self.end_reason = session.end_reason
        self.device_id = session.device_id
        self.created_at = session.created_at
        self.updated_at = session.updated_at

    def to_domain(self) -> Session:
        return Session(
            session_id=self.session_id,
            user_id=self.user_id,
            started_at=_ensure_aware_utc(self.started_at),
            expires_at=_ensure_aware_utc(self.expires_at),
            last_activity_at=_ensure_aware_utc(self.last_activity_at),
            activity_confirmation_required_at=_ensure_aware_utc(
                self.activity_confirmation_required_at
            ),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            status=SessionStatus(self.status),
            confirmed_at=_ensure_optional_aware_utc(self.confirmed_at),
            ended_at=_ensure_optional_aware_utc(self.ended_at),
            end_reason=self.end_reason,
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
