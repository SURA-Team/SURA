"""Uso do cargo pelas listas dos setores e pelos vinculos de usuario (TASK-ORG-010; SPEC-010).

Conta quantos setores listam o cargo, para a exclusao recusar com `JOB_TITLE_IN_USE`
o cargo que ainda esta em alguma lista. Os ocupantes e os convites pendentes pertencem
ao Servico de Usuarios (ADR-001) e vem de `countStructureUserLinks` (SPEC-010, D4).
"""

from __future__ import annotations

from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.application.ports.sector_job_title_repository import (
    SectorJobTitleRepository,
)
from org_api.application.ports.structure_link_counter import StructureLinkCounter


class SectorListJobTitleUsageInspector:
    """Implementa o `JobTitleUsageInspector` com os cargos por setor e as contagens reais."""

    def __init__(
        self,
        sector_job_titles: SectorJobTitleRepository,
        link_counter: StructureLinkCounter,
    ) -> None:
        self._sector_job_titles = sector_job_titles
        self._link_counter = link_counter

    def inspect(self, job_title_id: str) -> JobTitleUsage:
        count = self._link_counter.count_job_titles([job_title_id])[job_title_id]

        return JobTitleUsage(
            sectors_count=len(self._sector_job_titles.sectors_listing(job_title_id)),
            linked_users_count=count.linked_users_count,
            pending_invitations_count=count.pending_invitations_count,
        )
