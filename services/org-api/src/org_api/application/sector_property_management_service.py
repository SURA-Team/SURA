"""Bloco "Gestao por unidade" do detalhe do setor (SPEC-011, D7; `listSectorPropertyManagement`).

As propriedades e o responsavel principal do setor em cada uma vem do banco de Estrutura;
os nomes e o tamanho das equipes, do Servico de Usuarios. Sem resposta dele, o bloco segue:
os nomes saem omitidos, a busca vale so pelo nome da propriedade e a "Equipe" e nula. Fora do
alcance de `users.links.read` de quem consulta, a "Equipe" sai omitida (FR-009, D3).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    SectorNotFoundError,
)
from org_api.application.pagination import PagedResult, Slice, paginate
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.official_link import OfficialLinkReader
from org_api.application.ports.property_repository import (
    PropertyQuery,
    PropertyRepository,
)
from org_api.application.ports.property_sector_manager_repository import (
    PropertySectorManagerRepository,
)
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_link_counter import (
    SectorLinkCounter,
    SectorLinkCountUnavailableError,
)
from org_api.application.ports.sector_repository import SectorRepository
from org_api.application.ports.user_lookup import UserLookup, UserLookupUnavailableError
from org_api.application.scope_checks import resolve_property_reach
from org_api.domain.brazilian_states import states_of_region
from org_api.domain.permissions import SECTORS_READ, USERS_LINKS_READ, Principal
from org_api.domain.property import Property, PropertyStatus
from org_api.domain.search_text import normalize_search_text
from org_api.domain.status_filter import StatusFilter, selected_statuses

# A lista de unidades de um setor e de dezenas (D7): vem inteira do banco, porque a busca
# cruza o nome da propriedade com o do responsavel, que e dado de Usuarios.
_ALL_UNITS = 10_000


@dataclass(frozen=True, slots=True)
class SectorUnit:
    property: Property
    # Principal do setor na propriedade; None sem principal.
    manager_id: str | None
    manager_name: str | None
    # None quando o Servico de Usuarios nao responde a contagem.
    team_count: int | None
    # Falso com a propriedade fora do alcance de quem consulta: o campo sai omitido.
    team_in_reach: bool


class SectorPropertyManagementService:
    def __init__(
        self,
        sectors: SectorRepository,
        type_sectors: PropertyTypeSectorRepository,
        properties: PropertyRepository,
        sector_managers: PropertySectorManagerRepository,
        link_counter: SectorLinkCounter,
        user_lookup: UserLookup,
        official_links: OfficialLinkReader | None = None,
    ) -> None:
        self._sectors = sectors
        self._type_sectors = type_sectors
        self._properties = properties
        self._sector_managers = sector_managers
        self._link_counter = link_counter
        self._user_lookup = user_lookup
        self._official_links = official_links

    def list(
        self,
        principal: Principal,
        sector_id: str,
        page: int,
        page_size: int,
        status: StatusFilter = StatusFilter.ALL,
        search: str | None = None,
        region: str | None = None,
    ) -> PagedResult[SectorUnit]:
        """Unidades do setor, ativo ou inativo, por nome. Com `structures.sectors.read` so
        com o escopo `property`, so a propriedade do vinculo de quem consulta."""

        reach = resolve_property_reach(principal, SECTORS_READ, self._official_links)
        if self._sectors.get_by_id(sector_id) is None:
            raise SectorNotFoundError
        if not reach.unrestricted and reach.property_id is None:
            raise PermissionDeniedError(SECTORS_READ)

        units = self._units(sector_id, status, region)
        if not reach.unrestricted:
            units = [unit for unit in units if unit.property_id == reach.property_id]

        managers: dict[str, str | None] = {}
        names: dict[str, str] = {}
        term = normalize_search_text(search) if search else ""
        if term:
            managers = self._primaries(sector_id, units)
            names = self._names(list(managers.values()))
            units = [
                unit
                for unit in units
                if term in normalize_search_text(unit.data.name)
                or term in normalize_search_text(names.get(managers[unit.property_id] or "", ""))
            ]

        def fetch(offset: int, limit: int) -> Slice[Property]:
            return Slice(items=tuple(units[offset : offset + limit]), total_items=len(units))

        paged = paginate(fetch, page, page_size)
        if not term:
            managers = self._primaries(sector_id, paged.items)
            names = self._names(list(managers.values()))
        teams = self._team_counts(
            principal, sector_id, [unit.property_id for unit in paged.items]
        )

        return PagedResult(
            items=tuple(
                SectorUnit(
                    property=unit,
                    manager_id=managers[unit.property_id],
                    manager_name=names.get(managers[unit.property_id] or ""),
                    team_count=teams.get(unit.property_id),
                    team_in_reach=unit.property_id in teams,
                )
                for unit in paged.items
            ),
            page=paged.page,
            page_size=paged.page_size,
            total_items=paged.total_items,
            total_pages=paged.total_pages,
        )

    def _units(
        self, sector_id: str, status: StatusFilter, region: str | None
    ) -> list[Property]:
        """Propriedades dos tipos em que o setor esta (ADR-017), pelos filtros, por nome."""

        statuses = selected_statuses(status, PropertyStatus) or frozenset(PropertyStatus)
        units = [
            prop
            for property_type in self._type_sectors.types_of_sector(sector_id)
            for wanted in statuses
            for prop in self._properties.list_page(
                PropertyQuery(
                    status=wanted,
                    search_text=None,
                    document_digits=None,
                    property_type=property_type,
                    state_codes=states_of_region(region) if region else None,
                    sort_by=ListSortBy.NAME,
                    descending=False,
                    offset=0,
                    limit=_ALL_UNITS,
                )
            ).items
        ]

        return sorted(
            units,
            key=lambda prop: (normalize_search_text(prop.data.name), prop.property_id),
        )

    def _primaries(
        self, sector_id: str, units: Sequence[Property]
    ) -> dict[str, str | None]:
        return {
            unit.property_id: next(
                (
                    manager.user_id
                    for manager in self._sector_managers.get(
                        unit.property_id, sector_id
                    ).managers
                    if manager.primary
                ),
                None,
            )
            for unit in units
        }

    def _names(self, user_ids: Sequence[str | None]) -> dict[str, str]:
        wanted = [user_id for user_id in dict.fromkeys(user_ids) if user_id]
        if not wanted:
            return {}

        try:
            found = self._user_lookup.lookup(wanted)
        except UserLookupUnavailableError:
            return {}

        return {user_id: item.name for user_id, item in found.items() if item.name}

    def _team_counts(
        self, principal: Principal, sector_id: str, property_ids: list[str]
    ) -> dict[str, int | None]:
        """Equipe das propriedades no alcance de `users.links.read`, que so aceita o escopo
        `property`; as demais ficam fora do resultado. None e "indisponivel".

        So as do alcance vao na consulta, porque o Servico de Usuarios recusa o pedido
        inteiro quando uma delas esta fora (ADR-007).
        """

        if not property_ids:
            return {}

        try:
            reach = resolve_property_reach(
                principal, USERS_LINKS_READ, self._official_links
            )
        except PermissionDeniedError:
            return {}
        except DependencyUnavailableError:
            # Sem o vinculo nao se sabe o alcance: o mesmo que o Servico de Usuarios fora.
            return dict.fromkeys(property_ids)

        wanted = [property_id for property_id in property_ids if reach.covers(property_id)]
        if not wanted:
            return {}

        try:
            counts = self._link_counter.count([sector_id], wanted)
        except SectorLinkCountUnavailableError:
            return dict.fromkeys(wanted)

        return {
            property_id: count.linked_users_count
            for (_, property_id), count in counts.items()
        }
