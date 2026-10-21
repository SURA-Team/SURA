"""Port de leitura das identidades de usuario."""

from __future__ import annotations

from typing import Protocol

from users_api.domain.user import UserIdentity


class UserRepository(Protocol):
    def find_by_email(self, email: str) -> UserIdentity | None: ...

    def get_by_id(self, user_id: str) -> UserIdentity | None: ...
