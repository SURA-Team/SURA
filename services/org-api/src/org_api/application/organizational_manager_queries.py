"""Gestor organizacional: de um par e de quais pares (SPEC-035, D11; SPEC-038, D2; ADR-046 e
ADR-061).

Atende `resolveOrganizationalManager`, chamada pelo Servico de Gerenciamento de Tarefas para
passar ao gestor a tarefa cujo responsavel foi inativado, e `getOrganizationalManagerUnits`, o inverso:
as unidades (propriedade, setor) de que uma pessoa e gestor e os principais de setor que
respondem a ela, para o Painel da equipe. Nao confere permissao de usuario: o chamador e
autenticado pelo token de servico (ADR-031).

A regra e uma so nas duas operacoes (`RN-ORG-113`):

1. o responsavel especifico principal do setor na propriedade e o gestor do par, com a fonte
   `sector` (`RN-ORG-114`, SPEC-009);
2. sem principal especifico, vale o responsavel principal da propriedade, com a fonte
   `property` (`RN-ORG-115`, SPEC-013);
3. o principal do setor nao e gestor de si mesmo: o gestor dele e o responsavel principal da
   propriedade, com a fonte `property` (`RN-ORG-114` e `RN-ORG-115`, DEC-093).

Os responsaveis adicionais nunca contam (`RN-ORG-116`). A propriedade inativa nao tem gestor
(`RN-ORG-21`), e o setor inativo ou fora do tipo da propriedade nao gera unidade.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.ports.property_sector_manager_repository import (
    PropertySectorManagerRepository,
)
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_repository import SectorRepository
from org_api.domain.property import Property, PropertyStatus
from org_api.domain.property_sector_managers import primary_sector_manager
from org_api.domain.sector import SectorStatus

SOURCE_SECTOR = "sector"
SOURCE_PROPERTY = "property"


@dataclass(frozen=True, slots=True)
class OrganizationalManager:
    """Gestor resolvido; os dois campos nulos quando nenhuma regra se aplica."""

    manager_id: str | None
    source: str | None


NO_MANAGER = OrganizationalManager(manager_id=None, source=None)


@dataclass(frozen=True, slots=True)
class ManagedUnit:
    """`ManagedUnit` do contrato: um setor de uma propriedade de que a pessoa e gestor."""

    property_id: str
    property_name: str
    sector_id: str
    sector_name: str
    source: str


@dataclass(frozen=True, slots=True)
class ManagedSectorManager:
    """`ManagedSectorManager` do contrato: o principal de um setor, de quem a pessoa e gestor
    por ser o responsavel principal da propriedade (DEC-093). So ele, e nao o setor."""

    property_id: str
    property_name: str
    sector_id: str
    sector_name: str
    user_id: str


@dataclass(frozen=True, slots=True)
class ManagedPeople:
    """De quem a pessoa e gestor: os setores inteiros e os principais de setor."""

    units: tuple[ManagedUnit, ...] = ()
    sector_managers: tuple[ManagedSectorManager, ...] = ()


class OrganizationalManagerQueries:
    """Leitura do gestor organizacional, sem efeito colateral."""

    def __init__(
        self,
        properties: PropertyRepository,
        sector_managers: PropertySectorManagerRepository,
        type_sectors: PropertyTypeSectorRepository,
        sectors: SectorRepository,
    ) -> None:
        self._properties = properties
        self._sector_managers = sector_managers
        self._type_sectors = type_sectors
        self._sectors = sectors

    def resolve(
        self, property_id: str, sector_id: str | None = None, user_id: str | None = None
    ) -> OrganizationalManager:
        """O gestor do par; com `user_id`, o gestor dessa pessoa no par, que pula o principal
        do setor quando e ela mesma (DEC-093)."""

        prop = self._properties.get_by_id(property_id)
        # Propriedade inexistente ou inativa: sem gestor, sem 404 (RN-ORG-21).
        if prop is None or prop.status is not PropertyStatus.ACTIVE:
            return NO_MANAGER
        if sector_id is not None:
            primary = primary_sector_manager(
                self._sector_managers.get(property_id, sector_id).managers
            )
            if primary is not None and primary.user_id != user_id:
                return OrganizationalManager(manager_id=primary.user_id, source=SOURCE_SECTOR)
        # So o principal; os responsaveis adicionais nao sao gestor (RN-ORG-116).
        primary_id = prop.data.primary_manager_id
        if not primary_id:
            return NO_MANAGER

        return OrganizationalManager(manager_id=primary_id, source=SOURCE_PROPERTY)

    def managed_people(self, user_id: str) -> ManagedPeople:
        """As unidades e os principais de setor de que `user_id` e gestor, pelo nome da
        propriedade e do setor.

        Concorda com `resolve`: cada unidade devolvida resolve para `user_id` com a mesma
        fonte, nenhum outro par ativo resolve para ele, e o par de cada principal de setor,
        com o `user_id` do principal, tambem resolve para ele.
        """

        # (propriedade, setor) -> fonte; a fonte `sector` vence a `property` do mesmo par.
        found: dict[tuple[str, str], str] = {}
        properties: dict[str, Property] = {}
        # (propriedade, setor) -> principal do setor que responde a `user_id` (DEC-093).
        primaries: dict[tuple[str, str], str] = {}

        for sector_list in self._sector_managers.lists_of_user(user_id):
            primary = primary_sector_manager(sector_list.managers)
            if primary is not None and primary.user_id == user_id:
                found[(sector_list.property_id, sector_list.sector_id)] = SOURCE_SECTOR

        for prop in self._properties.list_by_manager(user_id):
            if prop.status is not PropertyStatus.ACTIVE or prop.data.primary_manager_id != user_id:
                continue
            properties[prop.property_id] = prop
            # Uma leitura por propriedade, e nao uma por setor do tipo.
            sector_primaries = {
                sector_list.sector_id: primary_sector_manager(sector_list.managers)
                for sector_list in self._sector_managers.lists_of_property(prop.property_id)
            }
            for sector_id in self._type_sectors.get(prop.data.type).sector_ids:
                key = (prop.property_id, sector_id)
                if key in found:
                    continue
                specific = sector_primaries.get(sector_id)
                # O setor com principal proprio e do principal dele (RN-ORG-114), e so o
                # principal do setor responde ao da propriedade (DEC-093).
                if specific is None:
                    found[key] = SOURCE_PROPERTY
                else:
                    primaries[key] = specific.user_id

        names = self._active_names([*found, *primaries], properties)
        return ManagedPeople(
            units=tuple(
                ManagedUnit(key[0], property_name, key[1], sector_name, found[key])
                for key, (property_name, sector_name) in names.items()
                if key in found
            ),
            sector_managers=tuple(
                ManagedSectorManager(key[0], property_name, key[1], sector_name, primaries[key])
                for key, (property_name, sector_name) in names.items()
                if key in primaries
            ),
        )

    def _active_names(
        self, pairs: Sequence[tuple[str, str]], properties: dict[str, Property]
    ) -> dict[tuple[str, str], tuple[str, str]]:
        """Nome da propriedade e do setor dos pares ativos, na ordem dos nomes."""

        missing = tuple({p for p, _ in pairs} - set(properties))
        if missing:
            properties = {**properties, **self._properties.get_by_ids(missing)}
        sectors = self._sectors.get_by_ids(tuple({s for _, s in pairs}))
        type_sector_ids: dict[str, frozenset[str]] = {}

        names: dict[tuple[str, str], tuple[str, str]] = {}
        for property_id, sector_id in pairs:
            prop = properties.get(property_id)
            sector = sectors.get(sector_id)
            # Propriedade ou setor inativo, ou setor que saiu do tipo, ficam fora.
            if prop is None or prop.status is not PropertyStatus.ACTIVE:
                continue
            if sector is None or sector.status is not SectorStatus.ACTIVE:
                continue
            allowed = type_sector_ids.setdefault(
                prop.data.type.value,
                frozenset(self._type_sectors.get(prop.data.type).sector_ids),
            )
            if sector_id not in allowed:
                continue
            names[(property_id, sector_id)] = (prop.data.name, sector.name)

        return dict(
            sorted(names.items(), key=lambda item: (_fold(item[1][0]), _fold(item[1][1]), item[0]))
        )


def _fold(name: str) -> str:
    """Nome sem acento e sem caixa, para a ordem alfabetica ("Água" antes de "Hotel")."""

    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()
