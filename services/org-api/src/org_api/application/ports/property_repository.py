"""Port de persistencia de propriedades."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.domain.property import Property, PropertyType
from org_api.domain.status_filter import StatusFilter


@dataclass(frozen=True, slots=True)
class PropertyQuery:
    """Filtros, ordenacao e fatia da listagem de propriedades (FEAT-ORG-007).

    Sem `status`, a listagem traz as propriedades ativas; com `active` ou `inactive`,
    so essa situacao (`RN-ORG-167`, `RN-ORG-168` e `RN-ORG-169`); com `all`, todas
    (DEC-012, SPEC-019). `search_text` ja chega
    normalizado (sem caixa e sem acento) e `document_digits` so quando o texto parece um
    CNPJ. `state_codes` e a regiao ja convertida nas siglas dos estados.
    """

    status: StatusFilter | None
    search_text: str | None
    document_digits: str | None
    property_type: PropertyType | None
    state_codes: tuple[str, ...] | None
    sort_by: ListSortBy
    descending: bool
    offset: int
    limit: int
    # Alcance do escopo `property` de quem consulta (ADR-007, SPEC-020); nulo e irrestrito.
    # E uma condicao da consulta, igual na pagina e no total (D4).
    property_ids: tuple[str, ...] | None = None


@dataclass(frozen=True, slots=True)
class PropertyPage:
    """Fatia paginada de propriedades e o total de itens da colecao."""

    items: tuple[Property, ...]
    total_items: int


class PropertyRepository(Protocol):
    """Persistencia das propriedades; a listagem omite as inativas e ordena por nome (`RN-ORG-169`)."""

    def save(
        self,
        prop: Property,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> None:
        """Grava a propriedade e, na mesma transacao, os itens de `history(anterior, nova)`
        (SPEC-012, D3); no cadastro, a anterior e None.


        Lanca PreconditionFailedError quando a propriedade gravada nao esta na versao
        anterior a da recebida, isto e, quando outra escrita aconteceu desde a leitura
        (ADR-017). A propriedade nova nao tem versao anterior.

        `before_commit` roda depois da gravacao e antes da confirmacao, com a propriedade
        bloqueada; se ele lancar, nada e gravado (SPEC-010, D1).
        """
        ...

    def inactivate(
        self,
        prop: Property,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> tuple[EndedSectorManagers, ...]:
        """Grava a propriedade inativa e, na mesma transacao, encerra os responsaveis de
        todos os setores dela, com as versoes das listas incrementadas (`RN-ORG-21`;
        SPEC-009, research D7).

        Devolve as listas que tinham responsaveis, para o evento
        `PropertySectorManagersEnded`, e as entrega a `history(anterior, nova, listas)`.
        Lanca PreconditionFailedError como `save`, e entao nada e gravado. `before_commit`
        age como em `save` e roda depois do encerramento dos responsaveis (SPEC-010, D1).
        """
        ...

    def get_by_id(self, property_id: str) -> Property | None: ...

    def get_by_ids(self, property_ids: tuple[str, ...]) -> dict[str, Property]:
        """Propriedades encontradas, em qualquer situacao, indexadas pelo identificador."""
        ...

    def get_by_document(self, document: str) -> Property | None: ...

    def list_by_manager(self, user_id: str) -> tuple[Property, ...]:
        """Propriedades em que o usuario e responsavel, principal ou adicional (SPEC-013)."""
        ...

    def list_page(self, query: PropertyQuery) -> PropertyPage: ...

    def list_selectable(self) -> tuple[Property, ...]: ...
