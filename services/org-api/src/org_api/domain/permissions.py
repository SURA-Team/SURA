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

# Permissao do Servico de Usuarios, fora do catalogo deste servico: decide se `cpf` e
# `email` existem nos itens de `listPropertyLinkedUsers` (TASK-ORG-056).
USERS_PERSONAL_DATA_READ = "users.personalData.read"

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

        A avaliacao de escopo (`self`, `team`, `sector`, `property` e
        `managementChain`, do ADR-007) ainda nao foi implementada neste servico. Ate
        la, uma permissao condicional nao autoriza a operacao, em modo fail closed.
        """

        return any(
            permission.code == code and permission.scope is None
            for permission in self.permissions
        )
