"""Modelo SQLAlchemy de sessao autenticada."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from auth_api.domain.session import (
    DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
    Session,
    SessionStatus,
)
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
    # Colunas legadas da confirmacao de atividade (TASK-AUTH-015): nullable e nunca lidas.
    activity_confirmation_required_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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
    # Sessao restrita pela troca obrigatoria de senha (ADR-026, TASK-AUTH-036).
    password_change_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=false(),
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
            ended_at=session.ended_at,
            end_reason=session.end_reason,
            device_id=session.device_id,
            password_change_required=session.password_change_required,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    def update_from_domain(self, session: Session) -> None:
        self.user_id = session.user_id
        self.status = session.status.value
        self.started_at = session.started_at
        self.expires_at = session.expires_at
        self.last_activity_at = session.last_activity_at
        self.ended_at = session.ended_at
        self.end_reason = session.end_reason
        self.device_id = session.device_id
        self.password_change_required = session.password_change_required
        self.created_at = session.created_at
        self.updated_at = session.updated_at

    def to_domain(
        self,
        *,
        inactivity_timeout_seconds: int = DEFAULT_SESSION_INACTIVITY_TIMEOUT_SECONDS,
        absolute_timeout_seconds: int = DEFAULT_SESSION_ABSOLUTE_TIMEOUT_SECONDS,
    ) -> Session:
        """Reconstroi a sessao com a politica do repositorio, ignorando as colunas legadas."""

        return Session(
            session_id=self.session_id,
            user_id=self.user_id,
            started_at=_ensure_aware_utc(self.started_at),
            expires_at=_ensure_aware_utc(self.expires_at),
            last_activity_at=_ensure_aware_utc(self.last_activity_at),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            status=SessionStatus(self.status),
            ended_at=_ensure_optional_aware_utc(self.ended_at),
            end_reason=self.end_reason,
            device_id=self.device_id,
            inactivity_timeout_seconds=inactivity_timeout_seconds,
            absolute_timeout_seconds=absolute_timeout_seconds,
            password_change_required=bool(self.password_change_required),
        )


def _ensure_optional_aware_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None

    return _ensure_aware_utc(value)


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)
