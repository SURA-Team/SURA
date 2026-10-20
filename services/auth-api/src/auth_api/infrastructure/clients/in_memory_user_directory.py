"""Servico de Usuarios em memoria, para testes (TASK-AUTH-030, TASK-AUTH-018)."""

from __future__ import annotations

from collections.abc import Iterable

from auth_api.application.ports.authorization import (
    AuthorizationSourceUnavailableError,
    UserAuthorization,
    UserNotAuthorizableError,
)
from auth_api.application.ports.user_directory import (
    UserDirectoryUnavailableError,
    UserIdentity,
)


class InMemoryUserDirectory:
    """Responde como o Servico de Usuarios e conta as consultas; `available=False` simula queda."""

    def __init__(
        self,
        identities: Iterable[UserIdentity] = (),
        authorizations: Iterable[UserAuthorization] = (),
    ) -> None:
        self._identities = {identity.user_id: identity for identity in identities}
        self._authorizations = {item.user_id: item for item in authorizations}
        self.available = True
        self.calls = 0
        self.authorization_calls = 0

    def put(self, identity: UserIdentity) -> None:
        self._identities[identity.user_id] = identity

    def put_authorization(self, authorization: UserAuthorization) -> None:
        self._authorizations[authorization.user_id] = authorization

    def remove_authorization(self, user_id: str) -> None:
        self._authorizations.pop(user_id, None)

    def get_authorization(
        self,
        user_id: str,
        correlation_id: str | None = None,
        access_token: str | None = None,
    ) -> UserAuthorization:
        """`getUserAuthorization`; usuario sem autorizacao responde como `USER_INVALID_STATE`."""

        self.authorization_calls += 1

        if not self.available:
            raise AuthorizationSourceUnavailableError

        authorization = self._authorizations.get(user_id)

        if authorization is None:
            raise UserNotAuthorizableError

        return authorization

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
