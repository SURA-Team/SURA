"""Portas dos repositorios do tasks-api.

Os repositorios recebem a mesma sessao de banco, e quem orquestra (o caso de uso) abre e
fecha a transacao: a tarefa e o item do historico sao gravados juntos (ADR-029). O
historico so recebe inclusao e leitura (D12).
"""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Protocol

from tasks_api.domain.history import HistoryEntry
from tasks_api.domain.my_tasks import BoxCounts, TaskBox, TaskSection
from tasks_api.domain.task import Task
from tasks_api.domain.task_search import LocalNow, SearchFilters


class DuplicateIdempotencyKeyError(Exception):
    """Outro pedido com a mesma `Idempotency-Key` do mesmo criador ja gravou a tarefa (D8)."""


class TaskRepository(Protocol):
    """Tarefas (`tasks`)."""

    def add(self, task: Task) -> None:
        """Grava a tarefa nova; `DuplicateIdempotencyKeyError` se a chave ja foi usada."""
        ...

    def get(self, task_id: str) -> Task | None:
        """A tarefa pelo identificador, inclusive a excluida (quem decide a visao e o caso de uso)."""
        ...

    def get_by_idempotency_key(self, created_by: str, idempotency_key: str) -> Task | None: ...

    def list_open(self) -> list[Task]:
        """As tarefas abertas e nao excluidas, para a reconciliacao (D10)."""
        ...

    def get_for_update(self, task_id: str) -> Task | None:
        """A tarefa com a linha travada ate o fim da transacao (`SELECT ... FOR UPDATE`)."""
        ...

    def update(self, task: Task) -> None:
        """Grava responsavel, propriedade e setor guardados, devolucao, exclusao, versao e
        `updated_at`.

        So para a reconciliacao, com a linha ja travada por `get_for_update`.
        """
        ...

    def save_if_version(self, task: Task, expected_version: int) -> Task:
        """Grava a alteracao da pessoa se a tarefa ainda esta na versao esperada (D4).

        `task` e a tarefa lida, com a mudanca aplicada e a `version` da leitura. Devolve a
        tarefa gravada, com a versao seguinte. `PreconditionFailedError` quando a versao ja
        e outra, e `TaskNotFoundError` quando a tarefa nao existe mais.
        """
        ...

    def list_by_box(
        self,
        actor_id: str,
        box: TaskBox,
        section: TaskSection,
        *,
        today: date,
        now_time: time,
        completed_since: datetime,
        page: int,
        page_size: int,
    ) -> list[Task]:
        """Uma pagina do bloco, sem as excluidas (SPEC-036, D3 e D11).

        `today` e `now_time` sao a data e a hora locais, com a hora no minuto. As abertas
        vem pelo grupo e pelo prazo; as concluidas desde `completed_since`, da mais recente
        para a mais antiga. Quem chama ja limitou `page` a ultima, pelas contagens.
        """
        ...

    def count_by_box(
        self,
        actor_id: str,
        box: TaskBox,
        *,
        today: date,
        now_time: time,
        completed_since: datetime,
    ) -> BoxCounts:
        """As contagens do bloco inteiro, com os mesmos filtros e grupos de `list_by_box`."""
        ...

    def team_open_counts(
        self, member_ids: Sequence[str], *, today: date, now_time: time
    ) -> dict[str, tuple[int, int]]:
        """`{ pessoa: (abertas, atrasadas) }` das tarefas atribuidas a equipe por outras
        pessoas, sem lembretes, devolvidas nem excluidas (SPEC-038, D4). Quem nao tem
        tarefa aberta fica de fora."""
        ...

    def team_completed_since(
        self, member_ids: Sequence[str], since: datetime
    ) -> list[tuple[date | None, time | None, datetime]]:
        """`(prazo, hora, conclusao)` das concluidas da equipe desde `since` (SPEC-038, D4)."""
        ...

    def search_visible(
        self,
        actor_id: str,
        filters: SearchFilters,
        *,
        local_now: LocalNow,
        page: int,
        page_size: int,
        team: Sequence[str] | None = None,
    ) -> list[Task]:
        """Uma pagina da busca no que `actor_id` ve, sem as excluidas (SPEC-039, D3 a D6).

        Com `team`, o alcance e outro: as tarefas atribuidas a essas pessoas por outra, sem
        os lembretes delas (`scope = team`).

        As abertas pelo prazo, com as sem prazo no fim, e depois as concluidas, da mais
        recente para a mais antiga, inclusive as de mais de 30 dias.
        """
        ...

    def count_visible(
        self,
        actor_id: str,
        filters: SearchFilters,
        *,
        local_now: LocalNow,
        team: Sequence[str] | None = None,
    ) -> int:
        """Quantos resultados `search_visible` tem com os mesmos filtros."""
        ...

    def visible_assignee_ids(
        self, actor_id: str, *, team: Sequence[str] | None = None
    ) -> list[str]:
        """Os responsaveis distintos do que `actor_id` ve, ou das tarefas de `team`, ate 500
        (SPEC-039, D7)."""
        ...

    def list_without_search_text(self, *, after_id: str | None, limit: int) -> list[Task]:
        """Tarefas sem texto buscavel, pelo `id`, depois de `after_id` (SPEC-039, D2)."""
        ...

    def fill_search_text(self, task: Task) -> bool:
        """Grava o texto da tarefa se ela ainda nao o tem, sem tocar em `version` nem em
        `updated_at`; devolve se gravou."""
        ...


class HistoryRepository(Protocol):
    """Historico da tarefa (`task_history`): sem metodo de alteracao nem de exclusao."""

    def add(self, entry: HistoryEntry) -> None: ...

    def list_for_task(self, task_id: str) -> list[HistoryEntry]:
        """Os itens da tarefa, do mais antigo para o mais novo."""
        ...


@dataclass(frozen=True, slots=True)
class Repositories:
    """Os repositorios de uma mesma transacao."""

    tasks: TaskRepository
    history: HistoryRepository


class UnitOfWork(Protocol):
    """Abre a transacao: confirma ao sair do bloco sem erro e desfaz tudo se houver erro.

    A tarefa e o item do historico sao gravados juntos (ADR-029); a auditoria sai depois
    do bloco, ja confirmado.
    """

    def __call__(self) -> AbstractContextManager[Repositories]: ...
