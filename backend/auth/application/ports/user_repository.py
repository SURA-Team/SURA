from __future__ import annotations

from typing import Protocol

from backend.auth.domain.entities.user import User


class UserRepositoryPort(Protocol):
    """Porta de leitura de usuário usada pelo caso de uso de login."""

    def get_by_email(self, email: str) -> User | None: ...
