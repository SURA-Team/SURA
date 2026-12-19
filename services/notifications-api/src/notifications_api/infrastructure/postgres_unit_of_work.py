"""Unidade de trabalho PostgreSQL: uma sessao e uma transacao para os tres repositorios."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session, sessionmaker

from notifications_api.application.ports.repositories import Repositories
from notifications_api.infrastructure.postgres_event_repository import (
    PostgresEventRepository,
)
from notifications_api.infrastructure.postgres_notification_repository import (
    PostgresNotificationRepository,
)
from notifications_api.infrastructure.postgres_push_device_repository import (
    PostgresPushDeviceRepository,
)


class PostgresUnitOfWork:
    """Abre a transacao: confirma ao sair sem erro e desfaz tudo se houver erro."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    @contextmanager
    def __call__(self) -> Iterator[Repositories]:
        with self._session_factory.begin() as session:
            yield Repositories(
                events=PostgresEventRepository(session),
                notifications=PostgresNotificationRepository(session),
                devices=PostgresPushDeviceRepository(session),
            )
