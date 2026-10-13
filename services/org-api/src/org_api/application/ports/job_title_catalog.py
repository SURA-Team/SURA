"""Port de consulta ao catalogo de cargos (TASK-ORG-004)."""

from __future__ import annotations

from typing import Protocol

from org_api.domain.job_title import JobTitleRef


class JobTitleCatalog(Protocol):
    """Resolve identificadores de cargo para os cargos existentes no catalogo."""

    def find_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitleRef]:
        """Devolve, por identificador, os cargos que existem. Os demais ficam de fora."""
        ...
