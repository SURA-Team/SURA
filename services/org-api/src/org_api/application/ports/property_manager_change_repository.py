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

from org_api.domain.property import Property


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

    def apply(self, record: AppliedManagerChange, properties: Sequence[Property]) -> None:
        """Grava as propriedades alteradas e o registro numa so transacao.

        Lanca PreconditionFailedError quando alguma propriedade mudou desde a leitura
        (ADR-017) e OperationAlreadyRecordedError quando a chave ja foi gravada. Nos dois
        casos, nada e gravado.
        """
        ...
