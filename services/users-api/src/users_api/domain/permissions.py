"""Permissoes declaradas pelo Servico de Usuarios usadas nas rotas (ADR-007).

Os codigos seguem o `x-sura-permissao` das operacoes do contrato de Usuarios.
"""

from __future__ import annotations

from dataclasses import dataclass

LINKS_READ = "users.links.read"
USERS_INACTIVATE = "users.users.inactivate"
USERS_TRANSFER = "users.users.transfer"
ROLES_READ = "users.roles.read"
JOB_TITLE_ROLES_UPDATE = "users.jobTitleRoles.update"
INVITATIONS_CREATE = "users.invitations.create"
USERS_READ = "users.users.read"


@dataclass(frozen=True, slots=True)
class GrantedPermission:
    """Permissao efetiva do usuario, irrestrita ou condicional a um escopo."""

    code: str
    scope: str | None = None


@dataclass(frozen=True, slots=True)
class Principal:
    """Permissoes efetivas de quem chama, resolvidas pela Auth API.

    `user_id` vem da claim `sub` do token, para a auditoria (ADR-008); nulo se a leitura
    falhar.
    """

    permissions: tuple[GrantedPermission, ...]
    user_id: str | None = None

    def has_unrestricted(self, code: str) -> bool:
        """Permissao sem escopo. Como no org-api, a avaliacao de escopo do ADR-007 ainda
        nao existe: uma permissao condicional nao autoriza, em modo fail closed."""

        return any(
            permission.code == code and permission.scope is None
            for permission in self.permissions
        )

    def scopes_of(self, code: str) -> frozenset[str | None]:
        """Escopos com que a permissao foi concedida; `None` e a concessao sem escopo.

        Usado pela transferencia (TASK-USER-017), que avalia os escopos `property` e
        `sector` (ADR-030). As demais operacoes continuam em `has_unrestricted`.
        """

        return frozenset(
            permission.scope for permission in self.permissions if permission.code == code
        )
