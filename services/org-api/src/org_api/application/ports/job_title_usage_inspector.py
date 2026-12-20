"""Port que informa onde um cargo esta em uso.

A exclusao e a inativacao do cargo dependem de dados que Estrutura Organizacional nao
guarda: os setores que listam o cargo (TASK-ORG-009 e TASK-ORG-010) e os ocupantes e
convites pendentes, que pertencem ao Servico de Usuarios (ADR-001).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class JobTitleUsage:
    """Uso de um cargo: setores que o listam, ocupantes ativos e convites pendentes."""

    sectors_count: int = 0
    linked_users_count: int = 0
    pending_invitations_count: int = 0

    @property
    def is_in_use(self) -> bool:
        return self.sectors_count > 0 or self.linked_users_count > 0


class JobTitleUsageInspector(Protocol):
    """Lanca StructureLinkCountUnavailableError quando o Servico de Usuarios nao responde."""

    def inspect(self, job_title_id: str) -> JobTitleUsage: ...


class NoJobTitleUsageInspector:
    """Informa que o cargo nao esta em uso: o padrao do servico construido sem inspetor.

    Nos ambientes, a ligacao usa o `SectorListJobTitleUsageInspector`, com as contagens
    reais (SPEC-010, D4).
    """

    def inspect(self, job_title_id: str) -> JobTitleUsage:
        del job_title_id
        return JobTitleUsage()
