"""Entidade de dominio para sessao autenticada."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum


class SessionStatus(str, Enum):
    """Estados possiveis de uma sessao de usuario."""

    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    REVOKED = "REVOKED"
    COMPROMISED = "COMPROMISED"
    LOGGED_OUT = "LOGGED_OUT"


@dataclass(slots=True)
class Session:
    """Representa uma sessao de usuario controlada pelo backend."""

    session_id: str
    user_id: str
    started_at: datetime
    expires_at: datetime
    last_activity_at: datetime
    activity_confirmation_required_at: datetime
    created_at: datetime
    updated_at: datetime
    status: SessionStatus = SessionStatus.ACTIVE
    confirmed_at: datetime | None = None
    ended_at: datetime | None = None
    end_reason: str | None = None
    device_id: str | None = None

    @classmethod
    def create(
        cls,
        *,
        session_id: str,
        user_id: str,
        started_at: datetime | None = None,
        session_ttl_seconds: int = 3600,
        activity_prompt_after_seconds: int = 2700,
        device_id: str | None = None,
    ) -> Session:
        """Cria uma sessao ativa com expiracao e janela de confirmacao."""

        current_time = started_at or datetime.now(UTC)

        return cls(
            session_id=session_id,
            user_id=user_id,
            started_at=current_time,
            expires_at=current_time + timedelta(seconds=session_ttl_seconds),
            last_activity_at=current_time,
            activity_confirmation_required_at=current_time
            + timedelta(seconds=activity_prompt_after_seconds),
            created_at=current_time,
            updated_at=current_time,
            device_id=device_id,
        )

    def is_active(self, current_time: datetime | None = None) -> bool:
        """Indica se a sessao ainda pode ser usada."""

        return self.status == SessionStatus.ACTIVE and not self.is_expired(current_time)

    def is_expired(self, current_time: datetime | None = None) -> bool:
        """Indica se a sessao expirou pelo status ou pelo horario limite."""

        now = current_time or datetime.now(UTC)

        return self.status == SessionStatus.EXPIRED or now >= self.expires_at

    def requires_activity_confirmation(self, current_time: datetime | None = None) -> bool:
        """Indica se a sessao esta na janela visual de confirmacao."""

        now = current_time or datetime.now(UTC)

        return (
            self.status == SessionStatus.ACTIVE
            and self.activity_confirmation_required_at <= now < self.expires_at
        )

    def seconds_remaining(self, current_time: datetime | None = None) -> int:
        """Retorna o tempo restante de sessao em segundos."""

        now = current_time or datetime.now(UTC)
        remaining_seconds = int((self.expires_at - now).total_seconds())

        return max(0, remaining_seconds)

    def confirm_activity(
        self,
        *,
        confirmed_at: datetime | None = None,
        session_ttl_seconds: int = 3600,
        activity_prompt_after_seconds: int = 2700,
    ) -> None:
        """Estende a sessao sem interagir com tokens."""

        current_time = confirmed_at or datetime.now(UTC)

        if not self.is_active(current_time):
            raise ValueError("Apenas sessoes ativas podem ser confirmadas.")

        self.expires_at = current_time + timedelta(seconds=session_ttl_seconds)
        self.activity_confirmation_required_at = current_time + timedelta(
            seconds=activity_prompt_after_seconds
        )
        self.confirmed_at = current_time
        self.last_activity_at = current_time
        self.updated_at = current_time

    def update_last_activity(self, at: datetime | None = None) -> None:
        """Atualiza o ultimo instante de atividade conhecido."""

        current_time = at or datetime.now(UTC)
        self.last_activity_at = current_time
        self.updated_at = current_time

    def mark_expired(self, at: datetime | None = None) -> None:
        """Marca a sessao como expirada."""

        self._finish(SessionStatus.EXPIRED, at, "expired")

    def revoke(self, *, at: datetime | None = None, reason: str | None = None) -> None:
        """Revoga a sessao por decisao administrativa ou de seguranca."""

        self._finish(SessionStatus.REVOKED, at, reason or "revoked")

    def mark_compromised(self, *, at: datetime | None = None, reason: str | None = None) -> None:
        """Marca a sessao como comprometida."""

        self._finish(SessionStatus.COMPROMISED, at, reason or "compromised")

    def mark_logged_out(self, *, at: datetime | None = None, reason: str | None = None) -> None:
        """Marca a sessao como encerrada por logout."""

        self._finish(SessionStatus.LOGGED_OUT, at, reason or "logged_out")

    def _finish(self, status: SessionStatus, at: datetime | None, reason: str) -> None:
        current_time = at or datetime.now(UTC)
        self.status = status
        self.ended_at = current_time
        self.end_reason = reason
        self.updated_at = current_time
