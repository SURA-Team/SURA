"""Consultas de identidade usadas pela Auth API (ADR-025, TASK-USER-001)."""

from __future__ import annotations

from users_api.application.errors import UserNotFoundError
from users_api.application.ports.user_repository import UserRepository
from users_api.domain.user import UserIdentity


class IdentityQueries:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    def find_by_email(self, email: str) -> UserIdentity:
        return _found(self._repository.find_by_email(email))

    def get_by_id(self, user_id: str) -> UserIdentity:
        return _found(self._repository.get_by_id(user_id))


def _found(identity: UserIdentity | None) -> UserIdentity:
    if identity is None:
        raise UserNotFoundError

    return identity
