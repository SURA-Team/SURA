"""Porta do log tecnico do Painel da equipe (SPEC-038, D12)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True, slots=True)
class TeamLogEntry:
    """O que a linha do log leva: contagens e latencias, nunca nomes nem titulos (D12).

    `latencies_ms` tem a latencia de cada dependencia consultada (`org-api`, `users-api`,
    `files-api` e o banco), em milissegundos.
    """

    operation: str
    units: int
    members: int
    correlation_id: str | None
    latencies_ms: dict[str, int] = field(default_factory=dict)


class TeamLog(Protocol):
    def record(self, entry: TeamLogEntry) -> None: ...
