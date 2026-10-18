"""`getUserAuthorization`: perfis e permissoes de um usuario para a Auth API (TASK-USER-004)."""

from __future__ import annotations

from users_api.application.errors import UserInvalidStateError, UserNotFoundError
from users_api.application.ports.authorization_repository import AuthorizationRepository
from users_api.application.ports.user_repository import UserRepository
from users_api.domain.authorization import (
    ADMIN_ROLE_CODE,
    NON_SESSION_STATUSES,
    Grant,
    UserAuthorization,
    merge_grants,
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

        if ADMIN_ROLE_CODE in roles:
            # O `admin` recebe todas as permissoes registradas, sem escopo (ADR-030).
            codes = self._authorization.list_active_permission_codes()
            permissions = merge_grants(Grant(code) for code in codes)
        else:
            permissions = merge_grants(self._authorization.list_role_grants(roles))

        return UserAuthorization(user_id=user_id, roles=roles, permissions=permissions)
