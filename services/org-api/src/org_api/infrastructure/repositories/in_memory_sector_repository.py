"""Repositorio em memoria de setores, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Callable
from threading import RLock

from org_api.application.errors import PreconditionFailedError
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.sector_repository import SectorPage, SectorQuery
from org_api.domain.history import HistoryReference
from org_api.domain.sector import Sector
from org_api.infrastructure.repositories.in_memory_history_repository import (
    InMemoryHistoryRepository,
)

# Os cargos da lista de um setor e os setores em que cada um esta, para o historico.
ListedJobTitles = tuple[
    tuple[HistoryReference, ...], dict[str, tuple[HistoryReference, ...]]
]


class InMemorySectorRepository:
    """Guarda os setores em dicionario, com a ordenacao da listagem.

    `lock` serializa as gravacoes. Os repositorios em memoria dos setores por tipo
    (TASK-ORG-015) e dos cargos por setor (TASK-ORG-010) usam a mesma trava: a inativacao,
    com a sua verificacao, e esses vinculos nao se intercalam, como no PostgreSQL. `history`
    guarda os itens do historico (SPEC-012).

    `listed_job_titles` e `clear_job_titles` leem e esvaziam a lista de cargos do setor
    inativado (SPEC-010, D8); quem os define e o repositorio das listas, que guarda os dados.
    """

    def __init__(
        self,
        sectors: list[Sector] | None = None,
        history: InMemoryHistoryRepository | None = None,
    ) -> None:
        self._sectors: dict[str, Sector] = {sector.sector_id: sector for sector in sectors or []}
        self.history = history or InMemoryHistoryRepository()
        self.lock = RLock()
        self.listed_job_titles: Callable[[str], ListedJobTitles] = lambda sector_id: ((), {})
        self.clear_job_titles: Callable[[str], None] = lambda sector_id: None

    def save(
        self,
        sector: Sector,
        history: HistoryWriter,
        check: Callable[[], None] | None = None,
    ) -> None:
        with self.lock:
            current = self._ensure_previous_version(sector)
            if current is not None and check is not None:
                check()

            self._sectors[sector.sector_id] = sector
            self.history.append(None, history(current, sector))

    def inactivate(
        self,
        sector: Sector,
        history: HistoryWriter,
        before_commit: Callable[[], None],
    ) -> int:
        with self.lock:
            current = self._ensure_previous_version(sector)
            job_titles, previous_sectors = self.listed_job_titles(sector.sector_id)
            # Os itens sao montados antes do cancelamento: a falha neles nao grava nada.
            entries = history(current, sector, job_titles, previous_sectors)
            before_commit()
            self._sectors[sector.sector_id] = sector
            self.clear_job_titles(sector.sector_id)
            self.history.append(None, entries)

            return len(job_titles)

    def _ensure_previous_version(self, sector: Sector) -> Sector | None:
        current = self._sectors.get(sector.sector_id)
        if current is not None and current.version != sector.version - 1:
            raise PreconditionFailedError

        return current

    def get_by_id(self, sector_id: str) -> Sector | None:
        return self._sectors.get(sector_id)

    def get_by_ids(self, sector_ids: tuple[str, ...]) -> dict[str, Sector]:
        return {
            sector_id: self._sectors[sector_id]
            for sector_id in sector_ids
            if sector_id in self._sectors
        }

    def get_by_normalized_name(self, normalized_name: str) -> Sector | None:
        for sector in self._sectors.values():
            if sector.normalized_name == normalized_name:
                return sector

        return None

    def list_page(self, query: SectorQuery) -> SectorPage:
        matching = [sector for sector in self._sectors.values() if _matches(sector, query)]
        matching.sort(key=_sort_key(query.sort_by), reverse=query.descending)

        return SectorPage(
            items=tuple(matching[query.offset : query.offset + query.limit]),
            total_items=len(matching),
        )

def _listing_order(sector: Sector) -> tuple[str, str]:
    return (sector.normalized_name, sector.sector_id)


def _matches(sector: Sector, query: SectorQuery) -> bool:
    # Vazio: sem filtro de situacao, como `status=all` (SPEC-006, D1).
    if query.statuses and sector.status not in query.statuses:
        return False

    if query.sector_type is not None and sector.type is not query.sector_type:
        return False

    if query.sector_ids is not None and sector.sector_id not in query.sector_ids:
        return False

    return query.search_text is None or query.search_text in sector.normalized_name


def _sort_key(sort_by: ListSortBy):
    if sort_by is ListSortBy.CREATED_AT:
        return lambda sector: (sector.created_at, sector.sector_id)

    return _listing_order
