"""Unidade de trabalho PostgreSQL: uma sessao e uma transacao para os tres repositorios."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session, sessionmaker

from chat_api.application.ports.repositories import Repositories
from chat_api.infrastructure.postgres_conversation_repository import (
    PostgresConversationRepository,
)
from chat_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from chat_api.infrastructure.postgres_member_repository import PostgresMemberRepository


class PostgresUnitOfWork:
    """Abre a transacao: confirma ao sair sem erro e desfaz tudo se houver erro."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    @contextmanager
    def __call__(self) -> Iterator[Repositories]:
        with self._session_factory.begin() as session:
            yield Repositories(
                members=PostgresMemberRepository(session),
                conversations=PostgresConversationRepository(session),
                history=PostgresHistoryRepository(session),
            )
