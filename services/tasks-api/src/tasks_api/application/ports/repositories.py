"""Portas dos repositorios do tasks-api.

Os repositorios recebem a mesma sessao de banco, e quem orquestra (o caso de uso) abre e
fecha a transacao: a tarefa e o item do historico sao gravados juntos (ADR-029). O
historico so recebe inclusao e leitura (D12).
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol

from tasks_api.domain.history import HistoryEntry
from tasks_api.domain.task import Task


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
        """Grava responsavel, propriedade e setor guardados, exclusao e `updated_at`."""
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
