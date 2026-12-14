"""Port do historico da Estrutura Organizacional, so de insercao (SPEC-012, D3; ADR-058)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Protocol

from org_api.domain.history import HistoryEntry

# O `history` que os metodos de escrita recebem: o repositorio o chama dentro da transacao,
# com os efeitos apurados nela (estado anterior da linha travada, listas encerradas,
# propriedades do tipo), e grava os itens devolvidos antes do commit. Os argumentos sao os
# de cada metodo. Quem o monta e o `HistoryRecorder`; `NO_HISTORY` nao grava nada.
HistoryWriter = Callable[..., Sequence[HistoryEntry]]


class HistoryRepository(Protocol):
    """Persistencia dos itens. Nao ha metodo de alterar nem de excluir, e nao deve haver: o
    item e imutavel (FR-003), e o banco recusa as duas operacoes (ADR-058)."""

    def append(self, transaction: Any, entries: Sequence[HistoryEntry]) -> None:
        """Insere os itens em lote, na ordem recebida e na transacao da alteracao.

        `transaction` e a transacao aberta por quem grava o registro: a sessao do
        SQLAlchemy no PostgreSQL; em memoria, None. Este metodo nunca faz commit: se a
        alteracao falha, o item some com ela, e o contrario tambem (FR-001).
        """
        ...
