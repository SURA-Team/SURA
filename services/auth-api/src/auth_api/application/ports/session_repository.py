"""Port de persistencia de sessoes."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from auth_api.domain.session import Session


class SessionRepository(Protocol):
    """Contrato esperado para persistencia de sessoes de usuario."""

    def save(self, session: Session) -> None: ...

    def get_by_id(self, session_id: str) -> Session | None: ...

    def get_active_by_id(self, session_id: str) -> Session | None: ...

    def mark_expired(self, session_id: str) -> bool: ...

    def extend_session(
        self,
        session_id: str,
        new_expires_at: datetime,
        confirmed_at: datetime,
    ) -> bool: ...

    def revoke(self, session_id: str, reason: str) -> bool: ...

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int: ...

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int: ...

    def mark_logged_out(self, session_id: str, reason: str) -> bool: ...

    def mark_compromised(self, session_id: str, reason: str) -> bool: ...

    def update_last_activity(self, session_id: str, at: datetime) -> bool: ...
