"""Port de Estrutura Organizacional para o acesso as pastas (SPEC-002, pesquisa R1 e R2).

Responsabilidades (`getUserManagedUnits` e, no sentido
inverso, `getUnitManagers`), tipo e nome da propriedade
(`lookupPropertiesByIds`) e a lista das propriedades ativas com os setores
(`listPropertyDirectory`, D1 do plano). Erros de dependencia levantam
`DirectoryUnavailableError`, de `user_access_directory`.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Protocol

from files_api.domain.folder import PropertyType


@dataclass(frozen=True, slots=True)
class ManagedUnits:
    """Unidades de que a pessoa e responsavel; a desconhecida recebe listas vazias."""

    properties: frozenset[str] = frozenset()
    property_sectors: frozenset[tuple[str, str]] = frozenset()


@dataclass(frozen=True, slots=True)
class PropertyInfo:
    property_id: str
    name: str
    property_type: PropertyType


@dataclass(frozen=True, slots=True)
class DirectorySector:
    sector_id: str
    name: str


@dataclass(frozen=True, slots=True)
class DirectoryProperty:
    property_id: str
    name: str
    property_type: PropertyType
    sectors: tuple[DirectorySector, ...] = field(default_factory=tuple)


class OrganizationDirectory(Protocol):
    def get_managed_units(self, user_id: str, correlation_id: str | None) -> ManagedUnits: ...

    def get_unit_managers(
        self,
        property_id: str,
        sector_id: str | None,
        correlation_id: str | None,
    ) -> tuple[str, ...]: ...

    def lookup_properties(
        self,
        property_ids: Iterable[str],
        correlation_id: str | None,
    ) -> dict[str, PropertyInfo]: ...

    def list_property_directory(
        self,
        correlation_id: str | None,
    ) -> tuple[DirectoryProperty, ...]: ...
