"""Cargos vinculados a um setor (TASK-ORG-010, FEAT-ORG-004).

O cargo vem do catalogo unico de cargos (ADR-020) e pode constar da lista de varios
setores, conforme o modelo decidido por Eduardo Kipper em 2026-10-06 (TASK-DOC-038). A
lista tem uma versao inteira propria, separada da versao do setor, que sobe a cada
substituicao, no padrao do ADR-017.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from org_api.domain.property_type_sectors import unique_in_order


@dataclass(frozen=True, slots=True)
class SectorJobTitles:
    """Lista de cargos de um setor e a versao dela."""

    sector_id: str
    job_title_ids: tuple[str, ...]
    version: int = 1

    @classmethod
    def empty(cls, sector_id: str) -> SectorJobTitles:
        """Setor sem cargo algum, na versao 1: estado valido, que antecede o primeiro vinculo."""

        return cls(sector_id=sector_id, job_title_ids=())

    def replaced_by(self, job_title_ids: tuple[str, ...] | list[str]) -> SectorJobTitles:
        """Retorna a lista substituida, sem repetidos, na versao seguinte."""

        return replace(
            self,
            job_title_ids=unique_in_order(job_title_ids),
            version=self.version + 1,
        )

    def removed_in(self, job_title_ids: tuple[str, ...] | list[str]) -> tuple[str, ...]:
        """Cargos que a lista atual tem e a nova lista retira."""

        kept = set(job_title_ids)

        return tuple(item for item in self.job_title_ids if item not in kept)
