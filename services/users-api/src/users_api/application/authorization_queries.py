"""`getUserAuthorization`: perfis e permissoes de um usuario para a Auth API (TASK-USER-004)."""

from __future__ import annotations

from users_api.application.errors import UserInvalidStateError, UserNotFoundError
from users_api.application.ports.authorization_repository import AuthorizationRepository
from users_api.application.ports.user_repository import UserRepository
from users_api.domain.authorization import (
    ADMIN_ROLE_CODE,
    NON_SESSION_STATUSES,
    UserAuthorization,
    resolve_permissions,
)


class AuthorizationQueries:
    def __init__(self, users: UserRepository, authorization: AuthorizationRepository) -> None:
        self._users = users
        self._authorization = authorization

    def get(self, user_id: str) -> UserAuthorization:
        identity = self._users.get_by_id(user_id)
        if identity is None:
            raise UserNotFoundError

        if identity.status in NON_SESSION_STATUSES:
            raise UserInvalidStateError

        roles = tuple(sorted(set(self._authorization.list_user_roles(user_id))))
        if not roles:
            # PENDENTE (TASK-USER-004): nenhuma fonte define a resposta para usuario sem
            # perfil, que a `RN-AUTH-12` proibe. Provisoriamente, recusa como situacao
            # invalida, para a Auth API negar o acesso (fail closed).
            raise UserInvalidStateError

        # O `admin` recebe as permissoes registradas, sem escopo, menos as marcadas com
        # `includedInAdmin: false`, que so chegam por outro perfil (ADR-030 e ADR-054).
        active_permissions = (
            self._authorization.list_active_permissions() if ADMIN_ROLE_CODE in roles else ()
        )
        permissions = resolve_permissions(
            roles, active_permissions, self._authorization.list_role_grants(roles)
        )

        return UserAuthorization(user_id=user_id, roles=roles, permissions=permissions)
