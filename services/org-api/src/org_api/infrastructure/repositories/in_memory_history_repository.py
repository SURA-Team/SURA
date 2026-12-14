"""Historico da Estrutura Organizacional em memoria, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from org_api.application.pagination import Slice
from org_api.application.ports.history_repository import (
    HistoryBlock,
    HistoryPosition,
    HistoryQuery,
    HistoryTotals,
)
from org_api.domain.history import HistoryEntry
from org_api.domain.scope import HistoryTarget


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

    def list_page(self, query: HistoryQuery, offset: int, limit: int) -> Slice[HistoryEntry]:
        found = self._find(query)

        return Slice(
            items=tuple(entry for _, entry in found[offset : offset + limit]),
            total_items=len(found),
        )

    def totals(self, query: HistoryQuery) -> HistoryTotals:
        found = self._find(query)

        return HistoryTotals(
            items=len(found),
            rows=sum(max(1, len(entry.changes)) for _, entry in found),
            last_sequence=max((position.sequence for position, _ in found), default=None),
        )

    def read_block(
        self,
        query: HistoryQuery,
        limit: int,
        after: HistoryPosition | None = None,
        last_sequence: int | None = None,
    ) -> HistoryBlock:
        block = [
            (position, entry)
            for position, entry in self._find(query)
            if (after is None or _order(position) < _order(after))
            and (last_sequence is None or position.sequence <= last_sequence)
        ][:limit]

        return HistoryBlock(
            entries=tuple(entry for _, entry in block),
            next_after=block[-1][0] if len(block) == limit else None,
        )

    def _find(self, query: HistoryQuery) -> list[tuple[HistoryPosition, HistoryEntry]]:
        return sorted(
            (
                (HistoryPosition(entry.occurred_at, sequence), entry)
                for sequence, entry in enumerate(self.entries, start=1)
                if _belongs(entry, query) and _passes(entry, query)
            ),
            key=lambda item: _order(item[0]),
            reverse=True,
        )


def _order(position: HistoryPosition) -> tuple[Any, int]:
    return position.occurred_at, position.sequence


def _belongs(entry: HistoryEntry, query: HistoryQuery) -> bool:
    if query.target is HistoryTarget.PROPERTY_SECTOR and entry.target is HistoryTarget.SECTOR:
        return entry.sector_id == query.sector_id

    return entry.target is query.target and (
        (entry.property_id, entry.sector_id, entry.job_title_id)
        == (query.property_id, query.sector_id, query.job_title_id)
    )


def _passes(entry: HistoryEntry, query: HistoryQuery) -> bool:
    wanted = query.filter

    return (
        (wanted.occurred_from is None or entry.occurred_at >= wanted.occurred_from)
        and (wanted.occurred_to is None or entry.occurred_at <= wanted.occurred_to)
        and (not wanted.actions or entry.action in wanted.actions)
    )
