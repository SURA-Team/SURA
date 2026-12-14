"""Historico da Estrutura Organizacional em memoria, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from org_api.domain.history import HistoryEntry


class InMemoryHistoryRepository:
    """Guarda os itens na ordem de gravacao, que desempata o mesmo instante.

    Em memoria nao ha transacao: o repositorio do registro chama `append` so depois de
    gravar a alteracao, sob a propria trava.
    """

    def __init__(self) -> None:
        self._entries: list[HistoryEntry] = []

    @property
    def entries(self) -> tuple[HistoryEntry, ...]:
        """Os itens gravados, do mais antigo para o mais novo."""

        return tuple(self._entries)

    def append(self, transaction: Any, entries: Sequence[HistoryEntry]) -> None:
        self._entries.extend(entries)
