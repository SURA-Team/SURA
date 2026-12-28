"""Catalogo das permissoes declaradas por Estrutura Organizacional.

Cada servico declara em codigo as proprias permissoes (ADR-007). Os codigos seguem o
`x-sura-permissao` das operacoes do contrato de Estrutura Organizacional.
"""

from __future__ import annotations

from dataclasses import dataclass

PROPERTIES_READ = "structures.properties.read"
PROPERTIES_CREATE = "structures.properties.create"
PROPERTIES_UPDATE = "structures.properties.update"
# Nao autoriza nenhuma operacao: marca quem pode ser escolhido como responsavel de
# propriedade em `listPropertyManagers` (TASK-ORG-020, D2).
PROPERTIES_MANAGE = "structures.properties.manage"
JOB_TITLES_READ = "structures.jobTitles.read"
JOB_TITLES_CREATE = "structures.jobTitles.create"
JOB_TITLES_UPDATE = "structures.jobTitles.update"
JOB_TITLES_DELETE = "structures.jobTitles.delete"
SECTORS_READ = "structures.sectors.read"
PROPERTY_TYPES_SECTORS_UPDATE = "structures.propertyTypeSectors.update"
SECTORS_CREATE = "structures.sectors.create"
SECTORS_UPDATE = "structures.sectors.update"
# Nome de tres partes da TASK-DOC-045: recurso aninhado em camelCase, sem quarta parte.
SECTOR_JOB_TITLES_UPDATE = "structures.sectorJobTitles.update"
# Declaradas pela SPEC-020 (pesquisa, D9): as operacoes que as exigem sao das SPEC-009,
# SPEC-012 e SPEC-013 (responsaveis do setor na propriedade, ADR-036, e historico, ADR-035).
PROPERTY_SECTOR_MANAGERS_UPDATE = "structures.propertySectorManagers.update"
HISTORY_READ = "structures.history.read"

# Permissao do Servico de Usuarios, fora do catalogo deste servico: decide se `email`
# existe nos itens de `listPropertyLinkedUsers` (TASK-ORG-056).
USERS_PERSONAL_DATA_READ = "users.personalData.read"
# Permissao do Servico de Usuarios, fora do catalogo deste servico: decide de quais
# propriedades a "Equipe" sai em `listSectorPropertyManagement` (SPEC-011, D3).
USERS_LINKS_READ = "users.links.read"

PERMISSION_CATALOG: tuple[str, ...] = (
    PROPERTIES_READ,
    PROPERTIES_CREATE,
    PROPERTIES_UPDATE,
    JOB_TITLES_READ,
    JOB_TITLES_CREATE,
    JOB_TITLES_UPDATE,
    JOB_TITLES_DELETE,
    SECTORS_READ,
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTORS_CREATE,
    SECTORS_UPDATE,
    SECTOR_JOB_TITLES_UPDATE,
    PROPERTIES_MANAGE,
    PROPERTY_SECTOR_MANAGERS_UPDATE,
    HISTORY_READ,
)

# Descricao de cada permissao no registro do catalogo (`registerPermissionCatalog`): o nome
# da acao na Matriz de permissoes de Estrutura Organizacional (TASK-ORG-020, D6). A matriz
# nao nomeia a acao de `structures.properties.read`, `.create` e `.update` nem de
# `structures.sectors.create`; esses quatro nomes seguem o padrao das demais acoes e estao
# PENDENTES de confirmacao no pull request da TASK-ORG-020.
PERMISSION_DESCRIPTIONS: dict[str, str] = {
    PROPERTIES_READ: "Consultar Propriedade",
    PROPERTIES_CREATE: "Cadastrar Propriedade",
    PROPERTIES_UPDATE: "Editar Propriedade",
    JOB_TITLES_READ: "Listar Cargos e Consultar Cargo",
    JOB_TITLES_CREATE: "Cadastrar Cargo",
    JOB_TITLES_UPDATE: "Editar Cargo",
    JOB_TITLES_DELETE: "Excluir Cargo",
    SECTORS_READ: "Consultar Setor",
    PROPERTY_TYPES_SECTORS_UPDATE: "Vincular Setor à Propriedade, pelo tipo de propriedade",
    SECTORS_CREATE: "Cadastrar Setor",
    SECTORS_UPDATE: "Editar Setor",
    SECTOR_JOB_TITLES_UPDATE: "Vincular Cargo ao Setor",
    PROPERTIES_MANAGE: "Ser escolhido como responsável de propriedade",
    # Nomes da Matriz de permissoes (secoes 2 e 9), declaradas pela SPEC-020 (D9).
    PROPERTY_SECTOR_MANAGERS_UPDATE: "Substituir os responsáveis do setor na propriedade",
    HISTORY_READ: "Consultar o histórico da Estrutura Organizacional",
}


# Escopos aceitos por permissao (SPEC-020, modelo de dados; Matriz de permissoes de
# Estrutura Organizacional e ADR-036). As permissoes fora do mapa nao aceitam escopo.
SCOPE_PROPERTY = "property"
PERMISSION_ALLOWED_SCOPES: dict[str, tuple[str, ...]] = {
    PROPERTIES_READ: (SCOPE_PROPERTY,),
    PROPERTIES_MANAGE: (SCOPE_PROPERTY,),
    PROPERTY_SECTOR_MANAGERS_UPDATE: (SCOPE_PROPERTY,),
    HISTORY_READ: (SCOPE_PROPERTY,),
}


@dataclass(frozen=True, slots=True)
class GrantedPermission:
    """Permissao efetiva do usuario, irrestrita ou condicional a um escopo."""

    code: str
    scope: str | None = None


@dataclass(frozen=True, slots=True)
class Principal:
    """Usuario autenticado e suas permissoes efetivas, resolvidas pela Auth API."""

    user_id: str | None
    permissions: tuple[GrantedPermission, ...]

    def has_unrestricted(self, code: str) -> bool:
        """Indica se o usuario possui a permissao sem restricao de escopo.

        As operacoes cuja permissao aceita escopo avaliam o alcance com `scopes_of` e
        `domain.scope` (ADR-007, SPEC-020); nas demais, a permissao com escopo nao
        autoriza, em modo fail closed.
        """

        return any(
            permission.code == code and permission.scope is None
            for permission in self.permissions
        )

    def scopes_of(self, code: str) -> frozenset[str | None]:
        """Escopos com que a permissao foi concedida; `None` e a concessao sem escopo."""

        return frozenset(
            permission.scope for permission in self.permissions if permission.code == code
        )
