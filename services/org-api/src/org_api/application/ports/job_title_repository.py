"""Port de persistencia do catalogo de cargos."""

from __future__ import annotations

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

    def update_parent(
        self,
        job_title_id: str,
        parent_job_title_id: str | None,
        updated_at: datetime,
        history: HistoryWriter,
    ) -> JobTitle:
        """Grava o cargo superior; recusa com `JobTitleHierarchyCycleError` o superior que
        esta abaixo do cargo.

        Na mesma transacao, grava os itens de `history(job_title_id, anterior, novo)`, com o
        identificador e o nome de cada superior, ou None no topo (SPEC-012, D6).

        A conferencia do ciclo e a gravacao acontecem juntas, para que duas definicoes
        simultaneas nao formem um ciclo entre si.
        """
        ...

    def update_data(
        self,
        job_title_id: str,
        data: JobTitleData,
        updated_at: datetime,
        history: HistoryWriter,
    ) -> JobTitle:
        """Troca so o nome e a descricao do cargo, lido de novo com a linha travada, e grava os
        itens de `history(anterior, novo)`.

        O cargo nao tem versao: sem a releitura, duas edicoes simultaneas gravariam o valor
        anterior errado no historico (SPEC-012, D3). Lanca JobTitleNotFoundError e
        JobTitleAlreadyExistsError.
        """
        ...

    def delete(self, job_title_id: str) -> None: ...
