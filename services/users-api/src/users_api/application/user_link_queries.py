"""Consultas de vinculos e contagens consumidas por Estrutura Organizacional (ADR-016).

`listPropertyUserLinks` e `countPropertyUserLinks` do contrato de Usuarios
(TASK-USER-003). So leitura: nenhuma das duas altera registro.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from users_api.application.errors import PermissionDeniedError
from users_api.application.ports.user_link_repository import UserLinkRepository
from users_api.domain.permissions import LINKS_READ, Principal
from users_api.domain.user import UserLink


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

        _require(principal, LINKS_READ)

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

        _require(principal, LINKS_READ)

        unique_ids = list(dict.fromkeys(property_ids))
        counts = self._repository.count_by_properties(unique_ids)

        return {property_id: counts.get(property_id, 0) for property_id in unique_ids}


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
