"""Pedido de envio de avisos no PostgreSQL (SPEC-037, T009; D3).

Rodam com `TASKS_TEST_POSTGRES_URL`. O Servico de Notificacoes e o
`FakeNotificationPublisher`; o relogio e injetado.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from stubs import FakeNotificationPublisher
from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    NotificationRecipient,
    PublishOutcome,
)
from tasks_database import requires_postgres

from tasks_api.application.notification_outbox import (
    NotificationOutboxDispatcher,
    retry_delay,
)
from tasks_api.infrastructure.database import create_session_factory
from tasks_api.infrastructure.database.models import NotificationOutboxModel
from tasks_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutbox,
    PostgresNotificationOutboxWriter,
)

pytestmark = requires_postgres

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> datetime:
        return self.now


class RejectingPublisher:
    """Servico de Notificacoes que recusa todo evento com 400 (erro de programacao)."""

    def publish(
        self, events: Sequence[NotificationEvent], correlation_id: str | None = None
    ) -> list[EventPublishResult]:
        return [
            EventPublishResult(
                event.event_key, PublishOutcome.REJECTED, "validation_error", 400
            )
            for event in events
        ]


@pytest.fixture
def session_factory(clean_engine: Engine) -> sessionmaker[Session]:
    return create_session_factory(clean_engine)


def _event(key: str = "t-1:tasks.taskAssigned:1") -> NotificationEvent:
    return NotificationEvent(
        event_key=key,
        type="tasks.taskAssigned",
        occurred_at=NOW,
        recipients=(NotificationRecipient("bruno"),),
        item_id="t-1",
        actor_id="ana",
    )


def _stage(session_factory: sessionmaker[Session], *events: NotificationEvent) -> None:
    with session_factory.begin() as session:
        writer = PostgresNotificationOutboxWriter(session)
        for event in events:
            writer.stage(event, NOW)


def _rows(session_factory: sessionmaker[Session]) -> list[NotificationOutboxModel]:
    with session_factory() as session:
        return list(session.scalars(select(NotificationOutboxModel)))


def _dispatcher(
    session_factory: sessionmaker[Session], publisher: object, clock: Clock
) -> NotificationOutboxDispatcher:
    return NotificationOutboxDispatcher(
        PostgresNotificationOutbox(session_factory),
        publisher,  # type: ignore[arg-type]
        clock=clock,
    )


def test_publica_e_apaga_o_pedido(session_factory: sessionmaker[Session]) -> None:
    publisher = FakeNotificationPublisher()
    _stage(session_factory, _event())

    report = _dispatcher(session_factory, publisher, Clock()).run_pass("c-1")

    assert report.published == ["t-1:tasks.taskAssigned:1"]
    assert list(publisher.published) == ["t-1:tasks.taskAssigned:1"]
    assert _rows(session_factory) == []


def test_o_evento_gravado_volta_igual(session_factory: sessionmaker[Session]) -> None:
    publisher = FakeNotificationPublisher()
    event = _event()
    _stage(session_factory, event)

    _dispatcher(session_factory, publisher, Clock()).run_pass("c-1")

    assert publisher.published[event.event_key] == event


def test_a_mesma_chave_nao_grava_dois_pedidos(
    session_factory: sessionmaker[Session],
) -> None:
    _stage(session_factory, _event())
    _stage(session_factory, _event())

    assert len(_rows(session_factory)) == 1


def test_duplicate_tambem_apaga(session_factory: sessionmaker[Session]) -> None:
    publisher = FakeNotificationPublisher()
    publisher.published["t-1:tasks.taskAssigned:1"] = _event()
    _stage(session_factory, _event())

    report = _dispatcher(session_factory, publisher, Clock()).run_pass("c-1")

    assert report.published == ["t-1:tasks.taskAssigned:1"]
    assert _rows(session_factory) == []


def test_servico_fora_guarda_e_repete_com_espera(
    session_factory: sessionmaker[Session],
) -> None:
    publisher = FakeNotificationPublisher(down=True)
    clock = Clock()
    _stage(session_factory, _event())
    dispatcher = _dispatcher(session_factory, publisher, clock)

    first = dispatcher.run_pass("c-1")

    [row] = _rows(session_factory)
    assert [failure.error_code for failure in first.retried] == ["network_error"]
    assert (row.attempts, row.last_error) == (1, "network_error")
    assert row.next_attempt_at == NOW + retry_delay(1)

    # Antes da espera, a passagem nao tenta de novo.
    assert dispatcher.run_pass("c-2").retried == []
    assert publisher.calls == 1

    # Depois da espera, com o servico de volta, o pedido sai e e apagado.
    publisher.down = False
    clock.now = NOW + retry_delay(1)
    assert dispatcher.run_pass("c-3").published == ["t-1:tasks.taskAssigned:1"]
    assert _rows(session_factory) == []


def test_recusado_fica_e_repete_uma_vez_por_hora(
    session_factory: sessionmaker[Session],
) -> None:
    _stage(session_factory, _event())

    report = _dispatcher(session_factory, RejectingPublisher(), Clock()).run_pass("c-1")

    [row] = _rows(session_factory)
    assert [failure.status_code for failure in report.rejected] == [400]
    assert (row.attempts, row.last_error) == (1, "validation_error")
    assert row.next_attempt_at == NOW + timedelta(hours=1)


def test_mais_de_30_dias_apaga_sem_publicar(
    session_factory: sessionmaker[Session],
) -> None:
    publisher = FakeNotificationPublisher(down=True)
    clock = Clock()
    _stage(session_factory, _event())
    clock.now = NOW + timedelta(days=30, seconds=1)

    report = _dispatcher(session_factory, publisher, clock).run_pass("c-1")

    assert report.purged == 1
    assert publisher.calls == 0
    assert _rows(session_factory) == []


def test_publicacao_imediata_ignora_o_pedido_reservado(
    session_factory: sessionmaker[Session],
) -> None:
    publisher = FakeNotificationPublisher()
    clock = Clock()
    _stage(session_factory, _event())
    outbox = PostgresNotificationOutbox(session_factory)
    # Outra passagem reservou o pedido por 60 segundos.
    outbox.claim_due(NOW, NOW + timedelta(seconds=60), 10)

    report = _dispatcher(session_factory, publisher, clock).publish_now(
        ["t-1:tasks.taskAssigned:1"], "c-1"
    )

    assert report.published == []
    assert publisher.calls == 0
    with session_factory() as session:
        count = session.execute(
            select(func.count()).select_from(NotificationOutboxModel)
        ).scalar_one()
    assert count == 1


def test_pedido_desfeito_com_a_transacao(
    session_factory: sessionmaker[Session],
) -> None:
    with pytest.raises(RuntimeError), session_factory.begin() as session:
        PostgresNotificationOutboxWriter(session).stage(_event(), NOW)
        raise RuntimeError("falha no fato")

    assert _rows(session_factory) == []
