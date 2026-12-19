"""Dois pedidos iguais ao mesmo tempo gravam um evento so (SPEC-040, T027; D3).

O segundo `INSERT` espera o commit do primeiro na unicidade de modulo e chave e nao
grava nada: um pedido volta `accepted`, o outro `duplicate`.
"""

from __future__ import annotations

import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime

from notifications_database import requires_postgres
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session
from stubs import TEST_CATALOG, FixedClock

from notifications_api.application.ports.repositories import Repositories
from notifications_api.application.publish_notifications import (
    EventCommand,
    PublishNotifications,
    RecipientCommand,
)
from notifications_api.infrastructure.database import (
    NotificationEventModel,
    create_session_factory,
)
from notifications_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

EVENT = EventCommand(
    event_key="file-1:released",
    type="files.fileReleased",
    occurred_at=datetime(2026, 12, 14, 11, 59, tzinfo=UTC),
    recipients=(RecipientCommand("user-3"),),
    item_id="file-1",
    params={"fileName": "a.pdf"},
)


class _SimultaneousUnitOfWork:
    """Abre a transacao e espera a outra thread abrir a dela antes de gravar."""

    def __init__(self, inner: PostgresUnitOfWork, barrier: threading.Barrier) -> None:
        self._inner = inner
        self._barrier = barrier

    @contextmanager
    def __call__(self) -> Iterator[Repositories]:
        with self._inner() as repositories:
            self._barrier.wait(timeout=10)
            yield repositories


def test_dois_pedidos_iguais_ao_mesmo_tempo_gravam_um_evento(clean_engine: Engine) -> None:
    barrier = threading.Barrier(2)
    unit_of_work = _SimultaneousUnitOfWork(
        PostgresUnitOfWork(create_session_factory(clean_engine)), barrier
    )
    use_case = PublishNotifications(unit_of_work, TEST_CATALOG, FixedClock())

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(use_case, [EVENT], "arquivos") for _ in range(2)]
        outcomes = sorted(future.result(timeout=20)[0].outcome for future in futures)

    assert outcomes == ["accepted", "duplicate"]
    with Session(clean_engine) as session:
        assert session.scalar(select(func.count()).select_from(NotificationEventModel)) == 1


def test_emissor_que_repete_depois_da_queda_entrega_uma_vez(clean_engine: Engine) -> None:
    use_case = PublishNotifications(
        PostgresUnitOfWork(create_session_factory(clean_engine)), TEST_CATALOG, FixedClock()
    )

    results = [use_case([EVENT], "arquivos")[0] for _ in range(3)]

    assert [result.outcome for result in results] == ["accepted", "duplicate", "duplicate"]
    assert results[0].event_id is not None
    assert results[1].event_id is None
