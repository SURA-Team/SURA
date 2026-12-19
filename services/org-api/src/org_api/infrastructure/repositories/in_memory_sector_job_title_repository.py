"""Repositorio em memoria dos cargos por setor, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Callable
from threading import RLock

from org_api.application.errors import PreconditionFailedError, UnknownJobTitlesError
from org_api.application.ports.history_repository import HistoryWriter
from org_api.domain.history import HistoryReference
from org_api.domain.sector import SectorAlreadyInactiveError, SectorType
from org_api.domain.sector_job_titles import SectorJobTitles
from org_api.infrastructure.repositories.in_memory_history_repository import (
    InMemoryHistoryRepository,
)
from org_api.infrastructure.repositories.in_memory_job_title_repository import (
    InMemoryJobTitleRepository,
)
from org_api.infrastructure.repositories.in_memory_sector_repository import (
    InMemorySectorRepository,
)


class InMemorySectorJobTitleRepository:
    """Guarda a lista e a versao de cada setor; a substituicao e atomica sob uma trava.

    Com `sectors`, a trava e a do repositorio de setores, e a substituicao confere de novo,
    sob ela, que o setor esta ativo; com `job_titles`, confere tambem que os cargos existem
    e que os que entram agora estao ativos. E o mesmo invariante do PostgreSQL: uma
    inativacao simultanea nao deixa setor inativo receber cargos. A inativacao do setor
    esvazia a lista dele por `clear` (SPEC-010, D8). `history` guarda os itens do historico
    (SPEC-012).
    """

    def __init__(
        self,
        sectors: InMemorySectorRepository | None = None,
        job_titles: InMemoryJobTitleRepository | None = None,
        history: InMemoryHistoryRepository | None = None,
    ) -> None:
        self._by_sector: dict[str, SectorJobTitles] = {}
        self._sectors = sectors
        self._job_titles = job_titles
        self.history = history or InMemoryHistoryRepository()
        self._lock = sectors.lock if sectors is not None else RLock()
        if sectors is not None:
            sectors.listed_job_titles = self.listed_by
            sectors.clear_job_titles = self.clear

    def get(self, sector_id: str) -> SectorJobTitles:
        return self._by_sector.get(sector_id, SectorJobTitles.empty(sector_id))

    def replace(
        self,
        sector_id: str,
        job_title_ids: tuple[str, ...],
        expected_version: int,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> SectorJobTitles:
        with self._lock:
            self._ensure_sector_active(sector_id)

            current = self.get(sector_id)
            if current.version != expected_version:
                raise PreconditionFailedError

            self._ensure_job_titles_allowed(job_title_ids, kept=set(current.job_title_ids))
            replaced = current.replaced_by(job_title_ids)
            previous_sectors = {
                job_title_id: self._sector_references(self.sectors_listing(job_title_id))
                for job_title_id in {*current.job_title_ids} ^ {*job_title_ids}
            }
            if before_commit is not None:
                before_commit()
            self._by_sector[sector_id] = replaced
            self.history.append(
                None,
                history(
                    self._sector_references((sector_id,))[0],
                    self._job_title_references(current.job_title_ids),
                    self._job_title_references(job_title_ids),
                    previous_sectors,
                ),
            )

            return replaced

    def listed_by(
        self, sector_id: str
    ) -> tuple[tuple[HistoryReference, ...], dict[str, tuple[HistoryReference, ...]]]:
        """Os cargos da lista e os setores em que cada um esta, com os nomes do momento."""

        with self._lock:
            job_title_ids = self.get(sector_id).job_title_ids

            return (
                self._job_title_references(job_title_ids),
                {
                    job_title_id: self._sector_references(self.sectors_listing(job_title_id))
                    for job_title_id in job_title_ids
                },
            )

    def clear(self, sector_id: str) -> None:
        """Esvazia a lista e sobe a versao dela."""

        with self._lock:
            self._by_sector[sector_id] = self.get(sector_id).replaced_by(())

    def sectors_listing(self, job_title_id: str) -> tuple[str, ...]:
        return tuple(
            sector_id
            for sector_id, job_titles in self._by_sector.items()
            if job_title_id in job_titles.job_title_ids
        )

    def job_titles_of_sector_type(self, sector_type: SectorType) -> frozenset[str]:
        """Sem o repositorio de setores, o tipo dos setores e desconhecido: nenhum cargo."""

        if self._sectors is None:
            return frozenset()

        with self._lock:
            found: set[str] = set()
            for sector_id, job_titles in self._by_sector.items():
                sector = self._sectors.get_by_id(sector_id)
                if sector is not None and sector.is_active and sector.type is sector_type:
                    found.update(job_titles.job_title_ids)

        return frozenset(found)

    def _sector_references(self, sector_ids: tuple[str, ...]) -> tuple[HistoryReference, ...]:
        """Setores com o nome do momento; sem o repositorio de setores, o nome fica nulo."""

        found = self._sectors.get_by_ids(sector_ids) if self._sectors is not None else {}

        return tuple(
            HistoryReference(sector_id, found[sector_id].name if sector_id in found else None)
            for sector_id in sector_ids
        )

    def _job_title_references(
        self, job_title_ids: tuple[str, ...]
    ) -> tuple[HistoryReference, ...]:
        found = self._job_titles.get_by_ids(job_title_ids) if self._job_titles is not None else {}

        return tuple(
            HistoryReference(
                job_title_id, found[job_title_id].name if job_title_id in found else None
            )
            for job_title_id in job_title_ids
        )

    def _ensure_sector_active(self, sector_id: str) -> None:
        """Recusa setor inexistente ou inativo, sob a trava dos setores."""

        if self._sectors is None:
            return

        sector = self._sectors.get_by_id(sector_id)
        if sector is None or not sector.is_active:
            raise SectorAlreadyInactiveError

    def _ensure_job_titles_allowed(self, job_title_ids: tuple[str, ...], kept: set[str]) -> None:
        """Todo cargo precisa existir; so o que entra na lista agora precisa estar ativo."""

        if self._job_titles is None:
            return

        found = self._job_titles.get_by_ids(job_title_ids)
        for job_title_id in job_title_ids:
            job_title = found.get(job_title_id)
            if job_title is None:
                raise UnknownJobTitlesError
            if not job_title.is_active and job_title_id not in kept:
                raise UnknownJobTitlesError
