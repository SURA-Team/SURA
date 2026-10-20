"""Catalogo das permissoes declaradas por Estrutura Organizacional.

Cada servico declara em codigo as proprias permissoes (ADR-007). Os codigos seguem o
`x-sura-permissao` das operacoes do contrato de Estrutura Organizacional.
"""

from __future__ import annotations

from dataclasses import dataclass

PROPERTIES_READ = "structures.properties.read"
PROPERTIES_CREATE = "structures.properties.create"
PROPERTIES_UPDATE = "structures.properties.update"
JOB_TITLES_READ = "structures.jobTitles.read"
JOB_TITLES_CREATE = "structures.jobTitles.create"
JOB_TITLES_UPDATE = "structures.jobTitles.update"
JOB_TITLES_DELETE = "structures.jobTitles.delete"
SECTORS_READ = "structures.sectors.read"
PROPERTY_TYPES_SECTORS_UPDATE = "structures.propertyTypes.sectors.update"
SECTORS_CREATE = "structures.sectors.create"
SECTORS_UPDATE = "structures.sectors.update"
# Nome de tres partes da TASK-DOC-045: recurso aninhado em camelCase, sem quarta parte.
SECTOR_JOB_TITLES_UPDATE = "structures.sectorJobTitles.update"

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
)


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
