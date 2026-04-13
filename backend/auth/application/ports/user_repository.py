from __future__ import annotations

from typing import Protocol

from backend.auth.domain.entities.user import User


class UserRepositoryPort(Protocol):
    def get_by_email(self, email: str) -> User | None: ...
