"""Repositorio in-memory de usuarios para desenvolvimento local e testes."""

from __future__ import annotations

from collections.abc import Iterable
from threading import RLock

from auth_api.domain.user import User


class InMemoryUserRepository:
    """Busca usuarios por e-mail sem persistencia externa."""

    def __init__(self, users: Iterable[User] = ()) -> None:
        self._users_by_email: dict[str, User] = {}
        self._users_by_id: dict[str, User] = {}
        self._lock = RLock()

        for user in users:
            self.save(user)

    def get_by_email(self, email: str, *, correlation_id: str | None = None) -> User | None:
        del correlation_id
        normalized_email = email.strip().lower()

        with self._lock:
            return self._users_by_email.get(normalized_email)

    def get_by_id(self, user_id: str, *, correlation_id: str | None = None) -> User | None:
        del correlation_id

        with self._lock:
            return self._users_by_id.get(user_id)

    def save(self, user: User) -> None:
        normalized_email = user.email.strip().lower()

        with self._lock:
            existing_user = self._users_by_email.get(normalized_email)

            if existing_user is not None and existing_user.user_id != user.user_id:
                self._users_by_id.pop(existing_user.user_id, None)

            self._users_by_email[normalized_email] = user
            self._users_by_id[user.user_id] = user

    def clear(self) -> None:
        with self._lock:
            self._users_by_email.clear()
            self._users_by_id.clear()
