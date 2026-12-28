"""Porta do log tecnico da busca de tarefas (SPEC-039, D9)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SearchLogEntry:
    """O que a linha do log leva: nunca o texto buscado, titulo ou nome de pessoa (D9).

    `filters` sao os nomes dos filtros presentes (`q`, `status`, `assigneeId`, `due`,
    `dueFrom` e `dueTo`), sem os valores.
    """

    operation: str
    scope: str
    filters: tuple[str, ...]
    results: int
    latency_ms: int
    correlation_id: str | None


class SearchLog(Protocol):
    def record(self, entry: SearchLogEntry) -> None: ...
