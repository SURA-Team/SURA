"""Consultas de vinculos e contagens consumidas por Estrutura Organizacional (ADR-016).

`listPropertyUserLinks` e `countPropertyUserLinks` do contrato de Usuarios
(TASK-USER-003), `countSectorUserLinks` e `listPropertyJobTitles` (TASK-USER-012). So
leitura: nenhuma delas altera registro.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from users_api.application.permission_checks import require_unrestricted
from users_api.application.ports.user_link_repository import UserLinkRepository
from users_api.domain.permissions import LINKS_READ, Principal
from users_api.domain.user import SectorLinkCount, UserLink


@dataclass(frozen=True, slots=True)
class UserLinkListResult:
    items: tuple[UserLink, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class UserLinkQueries:
    def __init__(self, repository: UserLinkRepository) -> None:
        self._repository = repository

    def list_links(
        self,
        principal: Principal,
        property_id: str,
        page: int,
        page_size: int,
    ) -> UserLinkListResult:
        """Pagina alem da ultima devolve a ultima, como o parametro `page` do contrato."""

        require_unrestricted(principal, LINKS_READ)

        effective_page = page
        result = self._repository.list_by_property(property_id, (page - 1) * page_size, page_size)
        total_pages = math.ceil(result.total_items / page_size)

        if total_pages and page > total_pages:
            effective_page = total_pages
            result = self._repository.list_by_property(
                property_id, (total_pages - 1) * page_size, page_size
            )

        return UserLinkListResult(
            items=result.items,
            page=effective_page,
            page_size=page_size,
            total_items=result.total_items,
            total_pages=total_pages,
        )

    def count_links(self, principal: Principal, property_ids: Sequence[str]) -> dict[str, int]:
        """Um item por `propertyId` distinto, na ordem recebida; desconhecida conta zero."""

        require_unrestricted(principal, LINKS_READ)

        unique_ids = list(dict.fromkeys(property_ids))
        counts = self._repository.count_by_properties(unique_ids)

        return {property_id: counts.get(property_id, 0) for property_id in unique_ids}

    def count_sector_links(
        self,
        principal: Principal,
        sector_ids: Sequence[str],
        property_ids: Sequence[str],
    ) -> list[SectorLinkCount]:
        """Um item por par setor e propriedade, sem repeticao, na ordem dos setores e, em
        cada setor, na das propriedades; par sem vinculo ou desconhecido conta zero."""

        require_unrestricted(principal, LINKS_READ)

        unique_sectors = list(dict.fromkeys(sector_ids))
        unique_properties = list(dict.fromkeys(property_ids))
        counts = self._repository.count_by_sectors_and_properties(
            unique_sectors, unique_properties
        )

        return [
            SectorLinkCount(sector_id, property_id, *counts.get((sector_id, property_id), (0, 0)))
            for sector_id in unique_sectors
            for property_id in unique_properties
        ]

    def list_job_titles(
        self, principal: Principal, property_ids: Sequence[str]
    ) -> dict[str, tuple[str, ...]]:
        """Um item por `propertyId` distinto, na ordem recebida; sem vinculo, lista vazia."""

        require_unrestricted(principal, LINKS_READ)

        unique_ids = list(dict.fromkeys(property_ids))
        job_titles = self._repository.job_titles_by_properties(unique_ids)

        return {property_id: job_titles.get(property_id, ()) for property_id in unique_ids}
