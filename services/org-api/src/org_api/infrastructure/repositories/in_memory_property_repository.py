"""Repositorio em memoria de propriedades, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import nullcontext
from threading import RLock

from org_api.application.errors import PreconditionFailedError
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_repository import PropertyPage, PropertyQuery
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.domain.property import Property, PropertyType
from org_api.domain.search_text import normalize_search_text
from org_api.domain.status_filter import StatusFilter
from org_api.infrastructure.repositories.in_memory_history_repository import (
    InMemoryHistoryRepository,
)
from org_api.infrastructure.repositories.in_memory_property_sector_manager_repository import (
    InMemoryPropertySectorManagerRepository,
)


class InMemoryPropertyRepository:
    """Guarda as propriedades em dicionario, com a ordenacao da listagem.

    Com `sector_managers`, a inativacao encerra os responsaveis dos setores sob a trava
    deles, como a transacao unica do PostgreSQL (SPEC-009, research D7). `history` guarda os
    itens do historico (SPEC-012).
    """

    def __init__(
        self,
        properties: list[Property] | None = None,
        sector_managers: InMemoryPropertySectorManagerRepository | None = None,
        history: InMemoryHistoryRepository | None = None,
    ) -> None:
        self._properties: dict[str, Property] = {}
        self._lock = RLock()
        self.sector_managers = sector_managers
        self.history = history or InMemoryHistoryRepository()
        for prop in properties or []:
            self.write(prop)

    def write(
        self, prop: Property, before_commit: Callable[[], None] | None = None
    ) -> Property | None:
        """Grava a propriedade, sem historico, e devolve a anterior, como `save_property`."""

        with self._lock:
            stored = self._properties.get(prop.property_id)
            if stored is not None and stored.version != prop.version - 1:
                raise PreconditionFailedError
            if before_commit is not None:
                before_commit()

            self._properties[prop.property_id] = prop

            return stored

    def save(
        self,
        prop: Property,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> None:
        with self._lock:
            self.history.append(None, history(self.write(prop, before_commit), prop))

    def inactivate(
        self,
        prop: Property,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> tuple[EndedSectorManagers, ...]:
        with self.sector_managers.lock if self.sector_managers is not None else nullcontext():
            previous = self.write(prop, before_commit)
            ended = (
                self.sector_managers.end_where(property_id=prop.property_id)
                if self.sector_managers is not None
                else ()
            )
            self.history.append(None, history(previous, prop, ended))

            return ended

    def get_by_id(self, property_id: str) -> Property | None:
        return self._properties.get(property_id)

    def get_by_ids(self, property_ids: tuple[str, ...]) -> dict[str, Property]:
        return {
            property_id: self._properties[property_id]
            for property_id in property_ids
            if property_id in self._properties
        }

    def get_by_document(self, document: str) -> Property | None:
        for prop in self._properties.values():
            if prop.document == document:
                return prop

        return None

    def list_by_manager(self, user_id: str) -> tuple[Property, ...]:
        """Propriedades em que o usuario e responsavel (SPEC-013, research D6)."""

        return tuple(
            prop
            for prop in sorted(self._properties.values(), key=_listing_order)
            if any(manager.user_id == user_id for manager in prop.data.managers)
        )

    def list_page(self, query: PropertyQuery) -> PropertyPage:
        matching = [prop for prop in self._properties.values() if _matches(prop, query)]
        matching.sort(key=_sort_key(query.sort_by), reverse=query.descending)

        return PropertyPage(
            items=tuple(matching[query.offset : query.offset + query.limit]),
            total_items=len(matching),
        )

    def list_selectable(self) -> tuple[Property, ...]:
        return tuple(
            prop
            for prop in sorted(self._properties.values(), key=_listing_order)
            if prop.accepts_new_links
        )

    def list_by_type(self, property_type: PropertyType) -> tuple[Property, ...]:
        return tuple(
            prop
            for prop in sorted(self._properties.values(), key=_listing_order)
            if prop.data.type is property_type
        )

    def count_by_type(self) -> dict[PropertyType, int]:
        counts = dict.fromkeys(PropertyType, 0)
        for prop in self._properties.values():
            if not prop.is_inactive:
                counts[prop.data.type] += 1

        return counts


def _listing_order(prop: Property) -> tuple[str, str]:
    return (prop.data.name.casefold(), prop.property_id)


def _matches(prop: Property, query: PropertyQuery) -> bool:
    if query.status is None:
        if prop.is_inactive:
            return False
    elif query.status is not StatusFilter.ALL and prop.status.value != query.status.value:
        return False

    if query.property_type is not None and prop.data.type is not query.property_type:
        return False

    if query.property_ids is not None and prop.property_id not in query.property_ids:
        return False

    if query.state_codes is not None and prop.data.state_code not in query.state_codes:
        return False

    return _matches_search(prop, query)


def _matches_search(prop: Property, query: PropertyQuery) -> bool:
    if query.search_text is None:
        return True

    if query.search_text in normalize_search_text(prop.data.name):
        return True

    return query.document_digits is not None and query.document_digits in prop.document


def _sort_key(sort_by: ListSortBy):
    if sort_by is ListSortBy.CREATED_AT:
        return lambda prop: (prop.created_at, prop.property_id)

    return _listing_order
