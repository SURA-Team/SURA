"""Historico da estrutura nos testes (SPEC-012): nomes controlados e leitura dos itens."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import count
from typing import Any

from org_api.application.history_recorder import HistoryRecorder
from org_api.application.ports.user_lookup import (
    UserLookupItem,
    UserLookupUnavailableError,
)
from org_api.domain.history import HistoryEntry


@dataclass
class HistoryNames:
    """`lookupUsersByIds` do historico: todo usuario existe e se chama `Nome <id>`.

    `available=False` simula o Servico de Usuarios fora do ar. `calls` guarda cada consulta.
    """

    available: bool = True
    calls: list[tuple[str, ...]] = field(default_factory=list)

    def lookup(
        self,
        user_ids: Sequence[str],
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> Mapping[str, UserLookupItem]:
        self.calls.append(tuple(user_ids))
        if not self.available:
            raise UserLookupUnavailableError

        return {
            user_id: UserLookupItem(id=user_id, name=f"Nome {user_id}", manager_candidate=False)
            for user_id in user_ids
        }


def history_recorder(names: HistoryNames | None = None) -> HistoryRecorder:
    """Registrador com identificadores `item-1`, `item-2` e assim por diante."""

    numbers = count(1)

    return HistoryRecorder(names or HistoryNames(), lambda: f"item-{next(numbers)}")


def history_summary(entries: Iterable[HistoryEntry]) -> list[tuple[Any, ...]]:
    """Cada item como `(registro, acao, origem, {campo: (anterior, novo)})`.

    O registro e o identificador dele; o do setor na propriedade e `propriedade/setor`.
    """

    return [
        (
            "/".join(
                key
                for key in (entry.property_id, entry.sector_id, entry.job_title_id)
                if key is not None
            ),
            entry.action.value,
            entry.origin.value if entry.origin is not None else None,
            {change.field: (change.previous_value, change.new_value) for change in entry.changes},
        )
        for entry in entries
    ]


def history_names(entry: HistoryEntry, field_name: str) -> tuple[list[str | None], list[str | None]]:
    """Nomes gravados das referencias anteriores e das novas de um campo."""

    change = next(item for item in entry.changes if item.field == field_name)

    return (
        [item.name for item in change.previous_references or ()],
        [item.name for item in change.new_references or ()],
    )
