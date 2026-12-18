"""Port de persistencia do catalogo de cargos."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Protocol

from org_api.application.ports.history_repository import HistoryWriter
from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus


class JobTitleSortBy(str, Enum):
    """Campos de ordenacao aceitos pelo contrato (`sortBy`)."""

    NAME = "name"
    CREATED_AT = "createdAt"


@dataclass(frozen=True, slots=True)
class JobTitleQuery:
    """Filtros, ordenacao e fatia da listagem de cargos.

    Com `job_title_ids`, so os cargos desse conjunto entram, antes da paginacao; e assim
    que o filtro `sectorType` chega ao repositorio (TASK-ORG-017). `statuses` vazio quer
    dizer sem filtro de situacao (`status=all`, SPEC-007, D1).
    """

    statuses: frozenset[JobTitleStatus]
    search: str | None
    sort_by: JobTitleSortBy
    descending: bool
    offset: int
    limit: int
    job_title_ids: frozenset[str] | None = None


@dataclass(frozen=True, slots=True)
class JobTitlePage:
    """Fatia paginada de cargos e o total de itens que atendem aos filtros."""

    items: tuple[JobTitle, ...]
    total_items: int


@dataclass(frozen=True, slots=True)
class JobTitleRemoval:
    """Cargo inativado ou excluido e os cargos que herdaram o superior dele (SPEC-010, D7).

    Os religados passam a ter como superior `job_title.parent_job_title_id`, ou o topo.
    """

    job_title: JobTitle
    relinked_job_title_ids: tuple[str, ...] = ()


class JobTitleRepository(Protocol):
    """Persistencia dos cargos; o nome e unico em todo o catalogo (`RN-ORG-78`)."""

    def save(self, job_title: JobTitle, history: HistoryWriter) -> None:
        """Grava o cargo e, na mesma transacao, os itens de `history(anterior, novo)`
        (SPEC-012, D3); no cadastro, o anterior e None.

        Recusa com `JobTitleAlreadyExistsError` se o nome ja e de outro.
        """
        ...

    def get_by_id(self, job_title_id: str) -> JobTitle | None: ...

    def get_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitle]:
        """Cargos encontrados, por identificador, em uma unica consulta; os demais ficam de fora."""
        ...

    def get_by_name_key(self, name_key: str) -> JobTitle | None: ...

    def list_page(self, query: JobTitleQuery) -> JobTitlePage: ...

    def descendant_ids(self, job_title_id: str) -> frozenset[str]:
        """Cargos abaixo do informado na arvore, em qualquer nivel, sem ele (ADR-030).

        Cargo inexistente ou sem cargos inferiores devolve conjunto vazio.
        """
        ...

    def child_ids(self, job_title_id: str) -> frozenset[str]:
        """Cargos diretamente abaixo do informado, ativos ou inativos (SPEC-010, D7)."""
        ...

    def update_parent(
        self,
        job_title_id: str,
        parent_job_title_id: str | None,
        updated_at: datetime,
        history: HistoryWriter,
    ) -> JobTitle:
        """Grava o cargo superior; recusa com `JobTitleHierarchyCycleError` o superior que
        esta abaixo do cargo e com `InvalidJobTitleParentError` o que nao existe ou esta
        inativo.

        Na mesma transacao, grava os itens de `history(job_title_id, anterior, novo)`, com o
        identificador e o nome de cada superior, ou None no topo (SPEC-012, D6).

        As conferencias e a gravacao acontecem juntas: duas definicoes simultaneas nao formam
        um ciclo entre si, e o superior inativado ou excluido enquanto esta gravacao esperava
        nao volta a ter cargos abaixo (SPEC-010, D7).
        """
        ...

    def update_data(
        self,
        job_title_id: str,
        data: JobTitleData,
        updated_at: datetime,
        history: HistoryWriter,
    ) -> JobTitle:
        """Troca so o nome e a descricao do cargo, lido de novo sob a trava da arvore, e grava
        os itens de `history(anterior, novo)`.

        O cargo nao tem versao: sem a releitura, duas edicoes simultaneas gravariam o valor
        anterior errado no historico (SPEC-012, D3), e a edicao que esperou uma inativacao
        reativaria o cargo, cujos convites ja foram cancelados (SPEC-010, D18). Lanca
        JobTitleNotFoundError e JobTitleAlreadyExistsError.
        """
        ...

    def activate(
        self, job_title_id: str, updated_at: datetime, history: HistoryWriter
    ) -> JobTitle:
        """Reativa o cargo lido de novo sob a trava da arvore, sem mudar o superior gravado, e
        grava os itens de `history(anterior, novo)` (SPEC-012, D3).

        Assim a reativacao que esperou a remocao do superior nao devolve o cargo para baixo
        dele (SPEC-010, D7). Lanca JobTitleNotFoundError e JobTitleAlreadyActiveError.
        """
        ...

    def inactivate(
        self,
        job_title_id: str,
        updated_at: datetime,
        history: HistoryWriter,
        before_commit: Callable[[], None],
    ) -> JobTitleRemoval:
        """Inativa o cargo lido de novo sob a trava da arvore (SPEC-010, D1 e D18) e grava os
        itens de `history(anterior, novo)` (SPEC-012, D3).

        Na mesma operacao, os cargos diretamente abaixo, ativos ou inativos, passam ao
        superior dele, ou ao topo (D7).

        Lanca JobTitleNotFoundError ou JobTitleAlreadyInactiveError quando outra escrita
        mudou o cargo. `before_commit` roda antes da confirmacao; se ele lancar, nada e
        gravado.
        """
        ...

    def delete(
        self, job_title_id: str, updated_at: datetime, history: HistoryWriter
    ) -> JobTitleRemoval:
        """Religa os cargos diretamente abaixo, como `inactivate`, e apaga o cargo.

        Lanca JobTitleNotFoundError e JobTitleInUseError; na recusa, nada e gravado.
        """
        ...
