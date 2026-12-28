"""Repositorio in-memory de credenciais para desenvolvimento local e testes."""

from __future__ import annotations

from collections.abc import Iterable
from threading import RLock

from auth_api.domain.user import UserCredential


class InMemoryCredentialRepository:
    """Guarda credenciais por identificador, sem persistencia externa."""

    def __init__(self, credentials: Iterable[UserCredential] = ()) -> None:
        self._credentials: dict[str, UserCredential] = {}
        self._lock = RLock()

        for credential in credentials:
            self.save(credential)

    def get_by_id(self, user_id: str) -> UserCredential | None:
        with self._lock:
            return self._credentials.get(user_id)

    def save(self, credential: UserCredential) -> None:
        with self._lock:
            self._credentials[credential.user_id] = credential
