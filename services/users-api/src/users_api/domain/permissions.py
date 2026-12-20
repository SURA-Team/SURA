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
USERS_REACTIVATE = "users.users.reactivate"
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

# Escopos aceitos (ADR-030, "Escopos aceitos por permissao"; SPEC-020, modelo de dados):
# `property` e `sector` na consulta de usuarios, no convite e na transferencia, `property`
# nos vinculos e nenhum escopo nas demais, inclusive `users.adminRole.assign`. O registro
# sai no mesmo deploy da avaliacao do escopo (SPEC-020, D10).
_PROPERTY_OR_SECTOR = (PermissionScope.PROPERTY, PermissionScope.SECTOR)
_PROPERTY = (PermissionScope.PROPERTY,)

# Catalogo completo, na ordem da TASK-USER-014. A descricao de cada permissao
# segue o texto do contrato.
PERMISSION_CATALOG: tuple[PermissionDefinition, ...] = (
    PermissionDefinition(USERS_READ, "Listar, buscar e consultar usuários.", _PROPERTY_OR_SECTOR),
    PermissionDefinition(USERS_INACTIVATE, "Inativar usuários.", ()),
    # Sem escopo: o inativo nao tem vinculo a avaliar (ADR-056, item 6).
    PermissionDefinition(
        USERS_REACTIVATE,
        "Reativar o usuário inativo com um novo vínculo oficial, para qualquer cargo, em "
        "qualquer propriedade e setor.",
        (),
    ),
    PermissionDefinition(
        USERS_TRANSFER,
        "Transferir usuários de propriedade ou de setor.",
        _PROPERTY_OR_SECTOR,
    ),
    PermissionDefinition(INVITATIONS_CREATE, "Convidar funcionários.", _PROPERTY_OR_SECTOR),
    PermissionDefinition(
        PERSONAL_DATA_READ,
        "Ver CPF, e-mail, telefone, endereço e documentos de outros usuários, e buscar "
        "usuários pelo e-mail.",
        (),
    ),
    PermissionDefinition(
        LINKS_READ, "Consultar os vínculos e as contagens de colaboradores.", _PROPERTY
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
        """Permissao sem escopo. As operacoes cuja permissao aceita escopo avaliam o alcance
        com `scopes_of` e `domain.scope` (ADR-007, SPEC-020); nas demais, a permissao com
        escopo nao autoriza, em modo fail closed."""

        return any(
            permission.code == code and permission.scope is None
            for permission in self.permissions
        )

    def scopes_of(self, code: str) -> frozenset[str | None]:
        """Escopos com que a permissao foi concedida; `None` e a concessao sem escopo.

        Base do alcance do escopo (`domain.scope`, SPEC-020) e da transferencia
        (TASK-USER-017, ADR-030).
        """

        return frozenset(
            permission.scope for permission in self.permissions if permission.code == code
        )
