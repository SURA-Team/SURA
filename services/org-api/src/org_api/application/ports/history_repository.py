"""Port do historico da Estrutura Organizacional, so de insercao e leitura (SPEC-012, D3,
D8 e D9; ADR-058)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from org_api.application.pagination import Slice
from org_api.domain.history import HistoryEntry, HistoryFilter
from org_api.domain.scope import HistoryTarget

# O `history` que os metodos de escrita recebem: o repositorio o chama dentro da transacao,
# com os efeitos apurados nela (estado anterior da linha travada, listas encerradas,
# propriedades do tipo), e grava os itens devolvidos antes do commit. Os argumentos sao os
# de cada metodo. Quem o monta e o `HistoryRecorder`; `NO_HISTORY` nao grava nada.
HistoryWriter = Callable[..., Sequence[HistoryEntry]]


@dataclass(frozen=True, slots=True)
class HistoryQuery:
    """De quem e o historico consultado e o filtro.

    So as chaves do registro sao preenchidas. O do setor na propriedade (`PROPERTY_SECTOR`)
    junta os itens do setor, que valem para todas as propriedades, e os daquele par (D8).
    """

    target: HistoryTarget
    property_id: str | None = None
    sector_id: str | None = None
    job_title_id: str | None = None
    filter: HistoryFilter = field(default_factory=HistoryFilter)


@dataclass(frozen=True, slots=True)
class HistoryPosition:
    """Lugar de um item na ordem da consulta, para ler o bloco seguinte pela chave."""

    occurred_at: datetime
    sequence: int


@dataclass(frozen=True, slots=True)
class HistoryBlock:
    """Bloco de itens; `next_after` e nulo quando nao ha mais nada para ler."""

    entries: tuple[HistoryEntry, ...]
    next_after: HistoryPosition | None


@dataclass(frozen=True, slots=True)
class HistoryTotals:
    """O que a exportacao confere antes de ler: itens, linhas do arquivo (uma por campo
    alterado, e uma para o item sem campos) e o maior `sequence`, nulo sem itens (D9)."""

    items: int
    rows: int
    last_sequence: int | None


class HistoryReader(Protocol):
    """Leitura dos itens, do mais novo para o mais antigo, por `occurred_at` e `sequence`."""

    def list_page(self, query: HistoryQuery, offset: int, limit: int) -> Slice[HistoryEntry]: ...

    def totals(self, query: HistoryQuery) -> HistoryTotals: ...

    def read_block(
        self,
        query: HistoryQuery,
        limit: int,
        after: HistoryPosition | None = None,
        last_sequence: int | None = None,
    ) -> HistoryBlock:
        """Ate `limit` itens depois de `after`, sem os gravados depois de `last_sequence`.

        Cada chamada usa a propria transacao: a exportacao nao segura uma conexao enquanto
        envia o arquivo.
        """
        ...


class HistoryRepository(HistoryReader, Protocol):
    """Persistencia dos itens. Nao ha metodo de alterar nem de excluir, e nao deve haver: o
    item e imutavel (FR-003), e o banco recusa as duas operacoes (ADR-058)."""

    def append(self, transaction: Any, entries: Sequence[HistoryEntry]) -> None:
        """Insere os itens em lote, na ordem recebida e na transacao da alteracao.

        `transaction` e a transacao aberta por quem grava o registro: a sessao do
        SQLAlchemy no PostgreSQL; em memoria, None. Este metodo nunca faz commit: se a
        alteracao falha, o item some com ela, e o contrario tambem (FR-001).
        """
        ...
