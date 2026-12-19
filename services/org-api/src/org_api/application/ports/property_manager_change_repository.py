"""Port das operacoes internas ja aplicadas sobre os responsaveis (SPEC-013, research D5).

Guarda o resultado de `applyUserPropertyManagerChange` pela chave da operacao, para que a
repeticao devolva o mesmo resultado sem aplicar de novo (data-model.md, "Operacao
aplicada").
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from org_api.application.ports.history_repository import HistoryWriter
from org_api.domain.property import Property
from org_api.domain.property_sector_managers import PropertySectorManagers


@dataclass(frozen=True, slots=True)
class AppliedManagerChange:
    """Operacao aplicada: chave, usuario, tipo, resumo do corpo e resultado devolvido."""

    operation_id: str
    user_id: str
    kind: str
    request_hash: str
    result: dict[str, Any]
    created_at: datetime


class OperationAlreadyRecordedError(Exception):
    """Outra chamada gravou a mesma chave antes desta (chamadas simultaneas)."""


class PropertyManagerChangeRepository(Protocol):
    def get(self, operation_id: str) -> AppliedManagerChange | None: ...

    def apply(
        self,
        record: AppliedManagerChange,
        properties: Sequence[Property],
        history: HistoryWriter,
        sector_lists: Sequence[PropertySectorManagers] = (),
    ) -> None:
        """Grava as propriedades alteradas, as listas do setor e o registro numa so
        transacao (SPEC-009, research D3, para `sector_lists`).

        Na mesma transacao, grava os itens de `history(propriedades, listas)`: os pares
        (anterior, nova) de cada propriedade e um `EndedSectorManagers` por lista do setor
        (SPEC-012, D3).

        Lanca PreconditionFailedError quando alguma propriedade ou lista mudou desde a
        leitura (ADR-017) e OperationAlreadyRecordedError quando a chave ja foi gravada.
        Nos dois casos, nada e gravado.
        """
        ...
