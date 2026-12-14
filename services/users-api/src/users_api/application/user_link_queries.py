"""Consultas de vinculos e contagens consumidas por Estrutura Organizacional (ADR-016).

`listPropertyUserLinks` e `countPropertyUserLinks` do contrato de Usuarios
(TASK-USER-003), `countSectorUserLinks` e `listPropertyJobTitles` (TASK-USER-012) e
`countStructureUserLinks` (SPEC-010). So leitura: nenhuma delas altera registro.

Com `users.links.read` so com o escopo `property`, todas as propriedades pedidas precisam
ser a do vinculo oficial de quem faz a requisicao: basta uma fora do alcance, ou a pessoa
sem vinculo, para 403, sem contagem nem lista parcial (ADR-007; DEC-016, q3). A contagem de
`countStructureUserLinks` nao pertence a uma propriedade e exige a permissao sem escopo
(SPEC-010, D14).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from users_api.application.errors import PermissionDeniedError
from users_api.application.permission_checks import require_unrestricted, resolve_reach
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.application.ports.user_link_repository import UserLinkRepository
from users_api.domain.invitation_target import InvitationTarget
from users_api.domain.permissions import LINKS_READ, Principal
from users_api.domain.user import (
    PropertyLinkCount,
    SectorLinkCount,
    StructureLinkCount,
    UserLink,
)


@dataclass(frozen=True, slots=True)
class UserLinkListResult:
    items: tuple[UserLink, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class UserLinkQueries:
    def __init__(self, repository: UserLinkRepository, links: OfficialLinkRepository) -> None:
        self._repository = repository
        self._links = links

    def list_links(
        self,
        principal: Principal,
        property_id: str,
        page: int,
        page_size: int,
    ) -> UserLinkListResult:
        """Pagina alem da ultima devolve a ultima, como o parametro `page` do contrato."""

        self._require_properties(principal, (property_id,))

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

    def count_links(
        self, principal: Principal, property_ids: Sequence[str]
    ) -> list[PropertyLinkCount]:
        """Um item por `propertyId` distinto, na ordem recebida; desconhecida conta zero."""

        self._require_properties(principal, property_ids)

        unique_ids = list(dict.fromkeys(property_ids))
        counts = self._repository.count_by_properties(unique_ids)

        return [
            PropertyLinkCount(property_id, *counts.get(property_id, (0, 0)))
            for property_id in unique_ids
        ]

    def count_sector_links(
        self,
        principal: Principal,
        sector_ids: Sequence[str],
        property_ids: Sequence[str],
    ) -> list[SectorLinkCount]:
        """Um item por par setor e propriedade, sem repeticao, na ordem dos setores e, em
        cada setor, na das propriedades; par sem vinculo ou desconhecido conta zero."""

        self._require_properties(principal, property_ids)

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

    def count_structure_links(
        self,
        principal: Principal,
        sector_id: str | None,
        job_title_ids: Sequence[str],
    ) -> list[StructureLinkCount]:
        """Um item por cargo distinto, na ordem recebida e so no setor informado, quando
        houver; sem cargo, um item para o setor. Desconhecido conta zero."""

        require_unrestricted(principal, LINKS_READ)

        wanted: list[str | None] = [*dict.fromkeys(job_title_ids)] or [None]
        counts = self._repository.count_by_targets(
            [
                InvitationTarget(sector_id=sector_id, job_title_id=job_title_id)
                for job_title_id in wanted
            ]
        )

        return [
            StructureLinkCount(sector_id, job_title_id, *count)
            for job_title_id, count in zip(wanted, counts, strict=True)
        ]

    def list_job_titles(
        self, principal: Principal, property_ids: Sequence[str]
    ) -> dict[str, tuple[str, ...]]:
        """Um item por `propertyId` distinto, na ordem recebida; sem vinculo, lista vazia."""

        self._require_properties(principal, property_ids)

        unique_ids = list(dict.fromkeys(property_ids))
        job_titles = self._repository.job_titles_by_properties(unique_ids)

        return {property_id: job_titles.get(property_id, ()) for property_id in unique_ids}

    def _require_properties(self, principal: Principal, property_ids: Sequence[str]) -> None:
        """Recusa com 403 se alguma propriedade pedida estiver fora do alcance (D6)."""

        reach = resolve_reach(principal, LINKS_READ, self._links)
        if not all(reach.covers_property(property_id) for property_id in property_ids):
            raise PermissionDeniedError(LINKS_READ)
