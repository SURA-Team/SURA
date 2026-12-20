"""Unidade de trabalho PostgreSQL: uma sessao e uma transacao para os repositorios.

A tarefa, o item do historico e o pedido de envio dos avisos sao gravados juntos (ADR-029;
SPEC-037, D3).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session, sessionmaker

from tasks_api.application.ports.repositories import Repositories
from tasks_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from tasks_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutboxWriter,
)
from tasks_api.infrastructure.postgres_task_repository import PostgresTaskRepository


class PostgresUnitOfWork:
    """Abre a transacao: confirma ao sair sem erro e desfaz tudo se houver erro."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    @contextmanager
    def __call__(self) -> Iterator[Repositories]:
        with self._session_factory.begin() as session:
            yield Repositories(
                tasks=PostgresTaskRepository(session),
                history=PostgresHistoryRepository(session),
                outbox=PostgresNotificationOutboxWriter(session),
            )
