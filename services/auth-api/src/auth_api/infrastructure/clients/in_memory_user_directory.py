"""Servico de Usuarios em memoria, para testes (TASK-AUTH-030)."""

from __future__ import annotations

from collections.abc import Iterable

from auth_api.application.ports.user_directory import (
    UserDirectoryUnavailableError,
    UserIdentity,
)


class InMemoryUserDirectory:
    """Responde como o Servico de Usuarios e conta as consultas; `available=False` simula queda."""

    def __init__(self, identities: Iterable[UserIdentity] = ()) -> None:
        self._identities = {identity.user_id: identity for identity in identities}
        self.available = True
        self.calls = 0

    def put(self, identity: UserIdentity) -> None:
        self._identities[identity.user_id] = identity

    def find_by_email(
        self,
        email: str,
        correlation_id: str | None = None,
    ) -> UserIdentity | None:
        self._consult()

        return next(
            (identity for identity in self._identities.values() if identity.email == email),
            None,
        )

    def get_by_id(
        self,
        user_id: str,
        correlation_id: str | None = None,
    ) -> UserIdentity | None:
        self._consult()

        return self._identities.get(user_id)

    def _consult(self) -> None:
        self.calls += 1

        if not self.available:
            raise UserDirectoryUnavailableError
