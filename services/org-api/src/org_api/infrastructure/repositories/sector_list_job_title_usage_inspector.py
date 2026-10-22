"""Uso do cargo pelas listas de cargos dos setores (TASK-ORG-010).

Conta quantos setores listam o cargo, para a exclusao recusar com `JOB_TITLE_IN_USE`
o cargo que ainda esta em alguma lista. Os ocupantes e os convites pendentes pertencem
ao Servico de Usuarios (ADR-001) e continuam zerados ate a TASK-ORG-005.
"""

from __future__ import annotations

from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.application.ports.sector_job_title_repository import (
    SectorJobTitleRepository,
)


class SectorListJobTitleUsageInspector:
    """Implementa o `JobTitleUsageInspector` a partir dos cargos por setor."""

    def __init__(self, sector_job_titles: SectorJobTitleRepository) -> None:
        self._sector_job_titles = sector_job_titles

    def inspect(self, job_title_id: str) -> JobTitleUsage:
        return JobTitleUsage(
            sectors_count=len(self._sector_job_titles.sectors_listing(job_title_id))
        )
