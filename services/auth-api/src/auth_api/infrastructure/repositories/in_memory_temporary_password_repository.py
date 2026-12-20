"""Repositorio in-memory da senha temporaria, para desenvolvimento local e testes."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from threading import RLock

from auth_api.application.ports.credential_repository import CredentialRepository
from auth_api.domain.temporary_password import (
    REISSUED_REASON,
    TemporaryPassword,
    TemporaryPasswordPurpose,
)
from auth_api.domain.user import UserCredential


class InMemoryTemporaryPasswordRepository:
    """Mesmo comportamento do PostgreSQL; a credencial vai para o repositorio informado."""

    def __init__(self, credentials: CredentialRepository) -> None:
        self._credentials = credentials
        self._issues: list[TemporaryPassword] = []
        self._lock = RLock()

    @property
    def credentials(self) -> CredentialRepository:
        return self._credentials

    @property
    def lock(self) -> RLock:
        """Lock que protege este repositorio."""

        return self._lock

    def find_by_idempotency_key(self, user_id: str, idempotency_key: str) -> TemporaryPassword | None:
        with self._lock:
            return next(
                (
                    issue
                    for issue in self._issues
                    if issue.user_id == user_id and issue.idempotency_key == idempotency_key
                ),
                None,
            )

    def find_active(self, user_id: str) -> TemporaryPassword | None:
        with self._lock:
            return next(
                (
                    issue
                    for issue in self._issues
                    if issue.user_id == user_id and issue.invalidated_at is None
                ),
                None,
            )

    def has_definitive_password(self, user_id: str) -> bool:
        credential = self._credentials.get_by_id(user_id)

        return credential is not None and credential.password_hash is not None

    def issue(
        self,
        temporary_password: TemporaryPassword,
        before_commit: Callable[[], None],
        *,
        purpose: TemporaryPasswordPurpose = TemporaryPasswordPurpose.INVITATION,
    ) -> TemporaryPassword:
        user_id = temporary_password.user_id

        with self._lock:
            existing = self.find_by_idempotency_key(user_id, temporary_password.idempotency_key)
            if existing is not None:
                return existing

            # Tudo ou nada: so grava depois que `before_commit` passa.
            before_commit()

            credential = self._credentials.get_by_id(user_id)
            if credential is None:
                self._credentials.save(UserCredential(user_id=user_id, password_hash=None))
            elif purpose is TemporaryPasswordPurpose.REACTIVATION:
                self._credentials.save(replace(credential, password_hash=None))
            self._invalidate(user_id, temporary_password.issued_at, REISSUED_REASON)
            self._issues.append(temporary_password)

            return temporary_password

    def invalidate_active(self, user_id: str, invalidated_at: datetime, reason: str) -> int:
        with self._lock:
            return self._invalidate(user_id, invalidated_at, reason)

    def _invalidate(self, user_id: str, invalidated_at: datetime, reason: str) -> int:
        count = 0
        for index, issue in enumerate(self._issues):
            if issue.user_id == user_id and issue.invalidated_at is None:
                self._issues[index] = replace(
                    issue, invalidated_at=invalidated_at, invalidation_reason=reason
                )
                count += 1

        return count
