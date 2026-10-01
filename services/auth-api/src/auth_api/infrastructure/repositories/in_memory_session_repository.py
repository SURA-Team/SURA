"""Repositorio in-memory de sessoes."""

from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from threading import RLock

from auth_api.domain.session import Session
from auth_api.settings import DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS


class InMemorySessionRepository:
    """Persistencia em memoria de sessoes para desenvolvimento e testes."""

    def __init__(
        self,
        *,
        activity_prompt_after_seconds: int = DEFAULT_SESSION_ACTIVITY_PROMPT_AFTER_SECONDS,
    ) -> None:
        self._activity_prompt_after_seconds = activity_prompt_after_seconds
        self._sessions_by_id: dict[str, Session] = {}
        self._lock = RLock()

    def save(self, session: Session) -> None:
        """Salva ou substitui uma sessao por id."""

        with self._lock:
            self._sessions_by_id[session.session_id] = deepcopy(session)

    def get_by_id(self, session_id: str) -> Session | None:
        """Busca uma sessao pelo identificador."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            return deepcopy(session) if session is not None else None

    def get_active_by_id(self, session_id: str) -> Session | None:
        """Busca uma sessao ativa e ainda nao expirada."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None or not session.is_active(datetime.now(UTC)):
                return None

            return deepcopy(session)

    def mark_expired(self, session_id: str) -> bool:
        """Marca uma sessao como expirada."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None:
                return False

            session.mark_expired()

            return True

    def extend_session(
        self,
        session_id: str,
        new_expires_at: datetime,
        confirmed_at: datetime,
    ) -> bool:
        """Estende uma sessao por confirmacao de atividade sem tocar em tokens."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None or not session.is_active(confirmed_at):
                return False

            session.expires_at = new_expires_at
            session.confirmed_at = confirmed_at
            session.last_activity_at = confirmed_at
            session.activity_confirmation_required_at = confirmed_at + timedelta(
                seconds=self._activity_prompt_after_seconds
            )
            session.updated_at = confirmed_at

            return True

    def revoke(self, session_id: str, reason: str) -> bool:
        """Revoga uma sessao."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None:
                return False

            session.revoke(reason=reason)

            return True

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga todas as sessoes ativas de um usuario."""

        with self._lock:
            revoked_count = 0

            for session in self._sessions_by_id.values():
                if session.user_id != user_id or not session.is_active(revoked_at):
                    continue

                session.revoke(at=revoked_at, reason=reason)
                revoked_count += 1

            return revoked_count

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int:
        """Revoga todas as sessoes ativas de um dispositivo."""

        with self._lock:
            revoked_count = 0

            for session in self._sessions_by_id.values():
                if session.device_id != device_id or not session.is_active(revoked_at):
                    continue

                session.revoke(at=revoked_at, reason=reason)
                revoked_count += 1

            return revoked_count

    def mark_logged_out(self, session_id: str, reason: str) -> bool:
        """Marca uma sessao como encerrada por logout voluntario."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None:
                return False

            session.mark_logged_out(reason=reason)

            return True

    def mark_compromised(self, session_id: str, reason: str) -> bool:
        """Marca uma sessao como comprometida."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None:
                return False

            session.mark_compromised(reason=reason)

            return True

    def update_last_activity(self, session_id: str, at: datetime) -> bool:
        """Atualiza o ultimo instante de atividade da sessao."""

        with self._lock:
            session = self._sessions_by_id.get(session_id)

            if session is None:
                return False

            session.update_last_activity(at)

            return True
