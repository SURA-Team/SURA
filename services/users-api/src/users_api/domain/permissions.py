"""Permissoes declaradas pelo Servico de Usuarios (ADR-007).

Os codigos seguem o `x-sura-permissao` das operacoes do contrato de Usuarios. O catalogo
`PERMISSION_CATALOG` e registrado pelo comando `users_api.register_permission_catalog`
(TASK-USER-014).
"""

from __future__ import annotations

from dataclasses import dataclass

from users_api.domain.authorization import PermissionDefinition, PermissionScope

CATALOG_SERVICE = "users"

USERS_READ = "users.users.read"
USERS_INACTIVATE = "users.users.inactivate"
USERS_TRANSFER = "users.users.transfer"
INVITATIONS_CREATE = "users.invitations.create"
PERSONAL_DATA_READ = "users.personalData.read"
LINKS_READ = "users.links.read"
ROLES_READ = "users.roles.read"
ROLES_CREATE = "users.roles.create"
ROLES_UPDATE = "users.roles.update"
ROLES_DELETE = "users.roles.delete"
JOB_TITLE_ROLES_UPDATE = "users.jobTitleRoles.update"
USER_ROLES_UPDATE = "users.userRoles.update"
ADMIN_ROLE_ASSIGN = "users.adminRole.assign"

# Escopos aceitos (ADR-030, "Escopos aceitos por permissao"): o contrato de Usuarios da
# `property` e `sector` ao convite e a transferencia, e nenhum escopo a
# `users.adminRole.assign`. As demais ficam sem escopo, por decisao de Eduardo Kipper de
# 2026-10-22 (TASK-USER-014), porque o users-api so aceita a permissao sem escopo
# (`Principal.has_unrestricted`). A avaliacao de escopo, quando vier, amplia os escopos
# num novo registro.
_PROPERTY_OR_SECTOR = (PermissionScope.PROPERTY, PermissionScope.SECTOR)

# Catalogo completo, na ordem da TASK-USER-014. A descricao de cada permissao
# segue o texto do contrato.
PERMISSION_CATALOG: tuple[PermissionDefinition, ...] = (
    PermissionDefinition(USERS_READ, "Listar, buscar e consultar usuários.", ()),
    PermissionDefinition(USERS_INACTIVATE, "Inativar usuários.", ()),
    PermissionDefinition(
        USERS_TRANSFER,
        "Transferir usuários de propriedade ou de setor.",
        _PROPERTY_OR_SECTOR,
    ),
    PermissionDefinition(INVITATIONS_CREATE, "Convidar funcionários.", _PROPERTY_OR_SECTOR),
    PermissionDefinition(
        PERSONAL_DATA_READ, "Ver CPF, endereço e documentos de outros usuários.", ()
    ),
    PermissionDefinition(
        LINKS_READ, "Consultar os vínculos e as contagens de colaboradores.", ()
    ),
    PermissionDefinition(
        ROLES_READ,
        "Consultar perfis, o catálogo de permissões, os perfis de um cargo e os perfis de "
        "um usuário.",
        (),
    ),
    PermissionDefinition(ROLES_CREATE, "Cadastrar perfis.", ()),
    PermissionDefinition(ROLES_UPDATE, "Editar perfis e vincular permissões.", ()),
    PermissionDefinition(ROLES_DELETE, "Excluir perfis.", ()),
    PermissionDefinition(JOB_TITLE_ROLES_UPDATE, "Definir os perfis de um cargo.", ()),
    PermissionDefinition(USER_ROLES_UPDATE, "Alterar os perfis de um usuário.", ()),
    PermissionDefinition(ADMIN_ROLE_ASSIGN, "Atribuir e remover o perfil admin.", ()),
)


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
