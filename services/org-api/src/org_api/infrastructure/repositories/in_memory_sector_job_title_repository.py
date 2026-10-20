"""Repositorio em memoria dos cargos por setor, para testes e ambiente local."""

from __future__ import annotations

from threading import Lock

from org_api.application.errors import PreconditionFailedError
from org_api.domain.sector_job_titles import SectorJobTitles


class InMemorySectorJobTitleRepository:
    """Guarda a lista e a versao de cada setor; a substituicao e atomica sob um Lock."""

    def __init__(self) -> None:
        self._by_sector: dict[str, SectorJobTitles] = {}
        self._lock = Lock()

    def get(self, sector_id: str) -> SectorJobTitles:
        return self._by_sector.get(sector_id, SectorJobTitles.empty(sector_id))

    def replace(
        self,
        sector_id: str,
        job_title_ids: tuple[str, ...],
        expected_version: int,
    ) -> SectorJobTitles:
        with self._lock:
            current = self.get(sector_id)
            if current.version != expected_version:
                raise PreconditionFailedError

            replaced = current.replaced_by(job_title_ids)
            self._by_sector[sector_id] = replaced

            return replaced

    def sectors_listing(self, job_title_id: str) -> tuple[str, ...]:
        return tuple(
            sector_id
            for sector_id, job_titles in self._by_sector.items()
            if job_title_id in job_titles.job_title_ids
        )
