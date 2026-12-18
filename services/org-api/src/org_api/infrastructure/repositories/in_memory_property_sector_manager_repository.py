"""Responsaveis do setor na propriedade em memoria, para testes e ambiente local (SPEC-009).

Os efeitos da transferencia, da inativacao e da retirada do setor do tipo usam
`write_lists` e `end_where`, chamados pelos outros repositorios em memoria sob a mesma
trava, como a transacao unica do PostgreSQL (research D3 e D7).
"""

from __future__ import annotations

from collections.abc import Sequence
from threading import RLock

from org_api.application.errors import PreconditionFailedError
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.domain.property_sector_managers import (
    PropertySectorManagers,
    SectorManager,
    order_sector_managers,
)
from org_api.infrastructure.repositories.in_memory_history_repository import (
    InMemoryHistoryRepository,
)


class InMemoryPropertySectorManagerRepository:
    def __init__(self, history: InMemoryHistoryRepository | None = None) -> None:
        self._lists: dict[tuple[str, str], PropertySectorManagers] = {}
        self.history = history or InMemoryHistoryRepository()
        self.lock = RLock()

    def get(self, property_id: str, sector_id: str) -> PropertySectorManagers:
        with self.lock:
            return self._lists.get(
                (property_id, sector_id), PropertySectorManagers.empty(property_id, sector_id)
            )

    def replace(
        self,
        property_id: str,
        sector_id: str,
        managers: Sequence[SectorManager],
        expected_version: int,
        history: HistoryWriter,
    ) -> PropertySectorManagers:
        updated = PropertySectorManagers(
            property_id, sector_id, order_sector_managers(managers), expected_version + 1
        )
        with self.lock:
            (previous,) = self.write_lists((updated,))
            self.history.append(
                None, history(property_id, sector_id, previous.managers, updated.managers)
            )

        return updated

    def lists_of_user(self, user_id: str) -> tuple[PropertySectorManagers, ...]:
        with self.lock:
            return tuple(
                self._lists[pair]
                for pair in sorted(self._lists)
                if any(manager.user_id == user_id for manager in self._lists[pair].managers)
            )

    def lists_of_property(self, property_id: str) -> tuple[PropertySectorManagers, ...]:
        with self.lock:
            return tuple(
                self._lists[pair]
                for pair in sorted(self._lists)
                if pair[0] == property_id and self._lists[pair].managers
            )

    def write_lists(
        self, updated: Sequence[PropertySectorManagers]
    ) -> tuple[PropertySectorManagers, ...]:
        """Confere todas as versoes antes de gravar qualquer lista, como a transacao, e
        devolve as anteriores, na ordem recebida."""

        with self.lock:
            previous = tuple(self.get(item.property_id, item.sector_id) for item in updated)
            for before, item in zip(previous, updated, strict=True):
                if before.version != item.version - 1:
                    raise PreconditionFailedError
            for item in updated:
                self._lists[(item.property_id, item.sector_id)] = item

            return previous

    def end_where(
        self,
        *,
        property_id: str | None = None,
        sector_ids: Sequence[str] = (),
        property_ids: Sequence[str] = (),
    ) -> tuple[EndedSectorManagers, ...]:
        with self.lock:
            ended = []
            for pair in sorted(self._lists):
                item = self._lists[pair]
                chosen = (property_id is not None and pair[0] == property_id) or (
                    property_id is None and pair[1] in sector_ids and pair[0] in property_ids
                )
                if not chosen:
                    continue
                # A versao sobe tambem na lista vazia, como no PostgreSQL (revisao do QA no
                # #145, item 3); so a que tinha responsaveis volta em `ended`.
                self._lists[pair] = PropertySectorManagers(pair[0], pair[1], (), item.version + 1)
                if not item.managers:
                    continue
                ended.append(
                    EndedSectorManagers(pair[0], pair[1], item.managers, (), item.version + 1)
                )

            return tuple(ended)
