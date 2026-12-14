"""Port de persistencia do catalogo de cargos."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Protocol

from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus


class JobTitleSortBy(str, Enum):
    """Campos de ordenacao aceitos pelo contrato (`sortBy`)."""

    NAME = "name"
    CREATED_AT = "createdAt"


@dataclass(frozen=True, slots=True)
class JobTitleQuery:
    """Filtros, ordenacao e fatia da listagem de cargos.

    Com `job_title_ids`, so os cargos desse conjunto entram, antes da paginacao; e assim
    que o filtro `sectorType` chega ao repositorio (TASK-ORG-017).
    """

    status: JobTitleStatus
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

    def save(self, job_title: JobTitle) -> None:
        """Grava o cargo; recusa com `JobTitleAlreadyExistsError` se o nome ja e de outro."""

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
    ) -> JobTitle:
        """Grava o cargo superior; recusa com `JobTitleHierarchyCycleError` o superior que
        esta abaixo do cargo.

        A conferencia do ciclo e a gravacao acontecem juntas, para que duas definicoes
        simultaneas nao formem um ciclo entre si.
        """
        ...

    def update_data(
        self, job_title_id: str, data: JobTitleData, updated_at: datetime
    ) -> JobTitle:
        """Troca so o nome e a descricao do cargo, lido de novo sob a trava da arvore.

        Assim a edicao que esperou uma inativacao nao reativa o cargo, cujos convites ja foram
        cancelados (SPEC-010, D18). Lanca JobTitleNotFoundError e JobTitleAlreadyExistsError.
        """
        ...

    def inactivate(
        self,
        job_title_id: str,
        updated_at: datetime,
        before_commit: Callable[[], None],
    ) -> JobTitle:
        """Inativa o cargo lido de novo sob a trava da arvore (SPEC-010, D1 e D18).

        Lanca JobTitleNotFoundError ou JobTitleAlreadyInactiveError quando outra escrita
        mudou o cargo. `before_commit` roda antes da confirmacao; se ele lancar, nada e
        gravado.
        """
        ...

    def delete(self, job_title_id: str) -> None: ...
