"""Porta dos nomes de cargo em Estrutura Organizacional (`lookupJobTitlesByIds`)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class JobTitleRef:
    id: str
    name: str
    status: str


class JobTitles(Protocol):
    """Indisponivel: `DependencyUnavailableError`; quem chama tira so o campo (D5)."""

    def lookup(self, ids: Sequence[str], correlation_id: str | None) -> list[JobTitleRef]: ...
