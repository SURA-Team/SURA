"""Port de persistencia dos cargos vinculados a cada setor (TASK-ORG-010)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from org_api.application.ports.history_repository import HistoryWriter
from org_api.domain.sector import SectorType
from org_api.domain.sector_job_titles import SectorJobTitles


class SectorJobTitleRepository(Protocol):
    """Guarda a lista de cargos e a versao de cada setor."""

    def get(self, sector_id: str) -> SectorJobTitles:
        """Lista vigente do setor; sem vinculo algum, a lista vazia na versao 1."""
        ...

    def replace(
        self,
        sector_id: str,
        job_title_ids: tuple[str, ...],
        expected_version: int,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> SectorJobTitles:
        """Substitui a lista completa em uma unica operacao e sobe a versao.

        Lanca PreconditionFailedError quando a versao gravada nao e `expected_version`,
        isto e, quando outra substituicao aconteceu desde a leitura. Nada e aplicado
        parcialmente.

        Na mesma transacao, grava os itens de `history(setor, cargos anteriores, cargos
        novos, setores anteriores de cada cargo incluido ou retirado)`, com o identificador e
        o nome de cada um (SPEC-012, D6).

        `before_commit` roda depois da gravacao e antes da confirmacao, com a lista
        bloqueada; se ele lancar, nada e gravado (SPEC-010, D1).
        """
        ...

    def sectors_listing(self, job_title_id: str) -> tuple[str, ...]:
        """Setores cuja lista inclui o cargo: a base do `JOB_TITLE_IN_USE` na exclusao."""
        ...

    def job_titles_of_sector_type(self, sector_type: SectorType) -> frozenset[str]:
        """Cargos listados por pelo menos um setor ATIVO do tipo: a base do filtro
        `sectorType` de `listJobTitles` (TASK-ORG-017)."""
        ...
