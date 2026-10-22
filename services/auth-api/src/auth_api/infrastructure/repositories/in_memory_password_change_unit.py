"""Unidade em memoria da troca de senha (TASK-AUTH-039 e TASK-AUTH-032)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from auth_api.application.ports.password_change_unit import (
    PasswordChange,
    PasswordChangeOutcome,
)
from auth_api.domain.session import SessionStatus
from auth_api.domain.temporary_password import PASSWORD_CHANGED_REASON
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.repositories.in_memory_refresh_token_repository import (
    InMemoryRefreshTokenRepository,
)
from auth_api.infrastructure.repositories.in_memory_session_repository import (
    InMemorySessionRepository,
)
from auth_api.infrastructure.repositories.in_memory_temporary_password_repository import (
    InMemoryTemporaryPasswordRepository,
)


class InMemoryPasswordChangeUnit:
    """Mesmo comportamento do PostgreSQL: tudo e conferido antes da primeira escrita.

    Sob os locks da senha temporaria e das sessoes (que os refresh tokens compartilham com a
    unidade de refresh), nenhuma emissao, cancelamento, renovacao ou outra troca fica no meio.
    """

    def __init__(
        self,
        temporary_passwords: InMemoryTemporaryPasswordRepository,
        sessions: InMemorySessionRepository,
        refresh_tokens: InMemoryRefreshTokenRepository,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._temporary_passwords = temporary_passwords
        # A mesma credencial que a emissao cria para o convidado.
        self._credentials = temporary_passwords.credentials
        self._sessions = sessions
        self._refresh_tokens = refresh_tokens
        self._clock = clock or (lambda: datetime.now(UTC))

    def complete(self, change: PasswordChange) -> PasswordChangeOutcome:
        with self._temporary_passwords.lock, self._sessions.lock:
            changed_at = self._clock()
            credential = self._credentials.get_by_id(change.user_id)

            if not self._still_valid(change, credential):
                return PasswordChangeOutcome(False, changed_at)

            # Vale tambem para o convidado, cuja credencial ainda nao tem senha definitiva.
            self._credentials.save(
                UserCredential(
                    user_id=change.user_id,
                    password_hash=change.new_password_hash,
                    roles=credential.roles if credential is not None else (),
                )
            )

            if change.first_access:
                self._temporary_passwords.invalidate_active(
                    change.user_id, changed_at, PASSWORD_CHANGED_REASON
                )
                current_session = self._sessions.get_by_id(change.session_id)
                current_session.password_change_required = False
                self._sessions.save(current_session)

            sessions_revoked = 0
            refresh_tokens_revoked = 0

            for session in self._sessions.find_by_user(change.user_id):
                if session.session_id == change.session_id:
                    continue

                # No primeiro acesso, so as sessoes abertas com a senha temporaria. Na sessao
                # comum, por enquanto, nenhuma: o efeito sobre elas e da TASK-AUTH-032.
                if not change.first_access or not session.password_change_required:
                    continue

                # Tambem nas sessoes vencidas: o refresh criaria a sucessora.
                refresh_tokens_revoked += self._refresh_tokens.revoke_all_by_session(
                    session.session_id, changed_at, PASSWORD_CHANGED_REASON
                )

                if session.status == SessionStatus.ACTIVE:
                    session.revoke(at=changed_at, reason=PASSWORD_CHANGED_REASON)
                    self._sessions.save(session)
                    sessions_revoked += 1

        return PasswordChangeOutcome(
            True, changed_at, sessions_revoked, refresh_tokens_revoked
        )

    def _still_valid(self, change: PasswordChange, credential: UserCredential | None) -> bool:
        """Mesma conferencia do PostgreSQL: a senha conferida e a sessao nao mudaram."""

        current_session = self._sessions.get_by_id(change.session_id)

        if (
            current_session is None
            or current_session.user_id != change.user_id
            or current_session.status != SessionStatus.ACTIVE
            or current_session.password_change_required != change.first_access
        ):
            return False

        if not change.first_access:
            return (
                credential is not None
                and credential.password_hash is not None
                and credential.password_hash == change.current_password_hash
            )

        temporary_password = self._temporary_passwords.find_active(change.user_id)

        return (
            temporary_password is not None
            and temporary_password.temporary_password_id == change.temporary_password_id
        )
