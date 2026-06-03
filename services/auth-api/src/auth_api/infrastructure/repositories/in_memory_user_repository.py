"""Repositorio in-memory de usuarios para desenvolvimento local e testes."""

from __future__ import annotations

from collections.abc import Iterable
from threading import RLock

from auth_api.domain.user import User


class InMemoryUserRepository:
    """Busca usuarios por e-mail sem persistencia externa."""

    def __init__(self, users: Iterable[User] = ()) -> None:
        self._users_by_email: dict[str, User] = {}
        self._lock = RLock()

        for user in users:
            self.save(user)

    def get_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()

        with self._lock:
            return self._users_by_email.get(normalized_email)

    def save(self, user: User) -> None:
        normalized_email = user.email.strip().lower()

        with self._lock:
            self._users_by_email[normalized_email] = user

    def clear(self) -> None:
        with self._lock:
            self._users_by_email.clear()
