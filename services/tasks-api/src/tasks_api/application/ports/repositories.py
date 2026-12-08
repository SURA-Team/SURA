"""Portas dos repositorios do tasks-api.

Os repositorios recebem a mesma sessao de banco, e quem orquestra (o caso de uso) abre e
fecha a transacao: a tarefa e o item do historico sao gravados juntos (ADR-029). O
historico so recebe inclusao e leitura (D12).
"""

from __future__ import annotations

from contextlib import AbstractContextManager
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


class HistoryRepository(Protocol):
    """Historico da tarefa (`task_history`): sem metodo de alteracao nem de exclusao."""

    def add(self, entry: HistoryEntry) -> None: ...

    def list_for_task(self, task_id: str) -> list[HistoryEntry]:
        """Os itens da tarefa, do mais antigo para o mais novo."""
        ...


class UnitOfWork(Protocol):
    """Transacao unica para a tarefa e o historico."""

    tasks: TaskRepository
    history: HistoryRepository

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


class UnitOfWorkFactory(Protocol):
    """Abre uma unidade de trabalho; sair do bloco sem `commit` desfaz tudo."""

    def __call__(self) -> AbstractContextManager[UnitOfWork]: ...
