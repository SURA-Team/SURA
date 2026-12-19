"""Port de persistencia de setores."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.listing import ListSortBy
from org_api.domain.sector import Sector, SectorStatus, SectorType


@dataclass(frozen=True, slots=True)
class SectorQuery:
    """Filtros, ordenacao e fatia da listagem de setores (FEAT-ORG-007).

    `statuses` sao as situacoes aceitas; vazio quer dizer sem filtro de situacao. O
    servico o monta a partir do `StatusFilter` (SPEC-006, D1). `search_text` ja chega normalizado (sem caixa e sem
    acento). `sector_ids` restringe a listagem aos setores indicados, e e como o filtro de
    presenca chega ao repositorio: o servico resolve os setores vinculados ao tipo de
    propriedade e passa os identificadores.
    """

    statuses: frozenset[SectorStatus]
    search_text: str | None
    sector_type: SectorType | None
    sector_ids: tuple[str, ...] | None
    sort_by: ListSortBy
    descending: bool
    offset: int
    limit: int


@dataclass(frozen=True, slots=True)
class SectorPage:
    """Fatia paginada de setores e o total de itens da colecao."""

    items: tuple[Sector, ...]
    total_items: int


class SectorRepository(Protocol):
    """Contrato de persistencia dos setores.

    A listagem filtra, ordena e pagina conforme `SectorQuery`: sem o filtro `status`, os
    inativos nao sao devolvidos (`listSectors`, `RN-ORG-167` e `RN-ORG-168`).
    """

    def save(
        self,
        sector: Sector,
        history: HistoryWriter,
        check: Callable[[], None] | None = None,
    ) -> None:
        """Grava o setor e, na mesma transacao, os itens de `history(anterior, novo)`
        (SPEC-012, D3); no cadastro, o anterior e None.

        Lanca SectorAlreadyExistsError quando o nome normalizado ja existe e
        PreconditionFailedError quando o setor gravado nao esta na versao anterior a do
        setor recebido, isto e, quando outra escrita aconteceu desde a leitura (ADR-017).
        """
        ...

    def inactivate(
        self,
        sector: Sector,
        history: HistoryWriter,
        before_commit: Callable[[], None],
    ) -> int:
        """Grava o setor ja inativado e esvazia a lista de cargos dele, numa so operacao.

        Na mesma transacao, grava os itens de `history(anterior, novo)` (SPEC-012, D3).

        Devolve quantos cargos sairam da lista, cuja versao sobe mesmo quando ela ja estava
        vazia; os cargos nao mudam e continuam nas listas dos demais setores (SPEC-010, D8).
        As recusas sao as de `save`.

        `before_commit` roda depois da comparacao da versao e antes da confirmacao, com o
        setor bloqueado contra o vinculo por tipo de propriedade e a substituicao da lista
        simultaneos; se ele lancar, nada e gravado (TASK-ORG-015; SPEC-010, D1).
        """
        ...

    def get_by_id(self, sector_id: str) -> Sector | None: ...

    def get_by_ids(self, sector_ids: tuple[str, ...]) -> dict[str, Sector]:
        """Os setores encontrados, ativos ou inativos, por identificador."""
        ...

    def get_by_normalized_name(self, normalized_name: str) -> Sector | None:
        """Procura o setor pelo nome sem caixa e sem acento (`RN-ORG-67`)."""
        ...

    def list_page(self, query: SectorQuery) -> SectorPage: ...
