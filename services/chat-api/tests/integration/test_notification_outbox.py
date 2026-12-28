"""Tabela `notification_outbox` e o repositório dela (SPEC-028, T032; modelo de dados;
pesquisa R4).

A mesma `eventKey` não grava outro pedido; o pedido gravado numa transação desfeita
some com ela; a reserva leva `next_attempt_at` adiante e não pega o reservado; o aceito
é apagado, o que falhou é reagendado, e o de mais de 30 dias é apagado. Roda com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from chat_database import requires_postgres
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sura_common.notifications import NotificationEvent, NotificationRecipient

from chat_api.infrastructure.database import create_session_factory
from chat_api.infrastructure.postgres_notification_outbox import (
    PostgresNotificationOutbox,
    PostgresNotificationOutboxWriter,
)

pytestmark = requires_postgres

T0 = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


def _event(key: str) -> NotificationEvent:
    return NotificationEvent(
        event_key=key,
        type="chat.message",
        occurred_at=T0,
        recipients=(NotificationRecipient("u-2", 1),),
        item_id="c-1",
        actor_id="u-1",
        params={"conversationType": "group"},
    )


@pytest.fixture
def factory(clean_engine: Engine) -> sessionmaker[Session]:
    return create_session_factory(clean_engine)


def _stage(factory: sessionmaker[Session], *keys: str, at: datetime = T0) -> None:
    with factory.begin() as session:
        writer = PostgresNotificationOutboxWriter(session)
        for key in keys:
            writer.stage(_event(key), at)


def _count(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM notification_outbox")).scalar_one()


def test_mesma_chave_nao_grava_outro_pedido(
    factory: sessionmaker[Session], clean_engine: Engine
) -> None:
    _stage(factory, "m-1:chat.message:1", "m-1:chat.message:1")
    _stage(factory, "m-1:chat.message:1")

    assert _count(clean_engine) == 1


def test_chave_unica_na_tabela(clean_engine: Engine) -> None:
    insert = text(
        "INSERT INTO notification_outbox (id, event_key, event, next_attempt_at, created_at)"
        " VALUES (:id, 'k', '{}', now(), now())"
    )
    with clean_engine.begin() as connection:
        connection.execute(insert, {"id": "a"})
    with pytest.raises(IntegrityError), clean_engine.begin() as connection:
        connection.execute(insert, {"id": "b"})


def test_transacao_desfeita_leva_o_pedido(
    factory: sessionmaker[Session], clean_engine: Engine
) -> None:
    with pytest.raises(RuntimeError), factory.begin() as session:
        PostgresNotificationOutboxWriter(session).stage(_event("k-1"), T0)
        raise RuntimeError("desfaz")

    assert _count(clean_engine) == 0


def test_reserva_publica_e_reagenda(factory: sessionmaker[Session], clean_engine: Engine) -> None:
    _stage(factory, "k-1", "k-2", "k-3")
    outbox = PostgresNotificationOutbox(factory)
    lease = T0 + timedelta(seconds=60)

    claimed = outbox.claim_due(T0, lease, limit=2)
    assert len(claimed) == 2
    assert {entry.event.event_key for entry in claimed} <= {"k-1", "k-2", "k-3"}
    assert claimed[0].event == _event(claimed[0].event.event_key)
    # O reservado não volta antes do fim da reserva.
    [rest] = outbox.claim_due(T0, lease, limit=10)
    assert rest.event.event_key not in {entry.event.event_key for entry in claimed}
    assert outbox.claim_due(T0, lease, limit=10) == []
    assert outbox.claim_keys(["k-1"], T0, lease) == []

    outbox.delete([claimed[0].entry_id])
    outbox.reschedule(claimed[1].entry_id, 1, T0, "network_error")
    [again] = outbox.claim_keys([claimed[1].event.event_key], T0, lease)
    assert again.attempts == 1
    assert _count(clean_engine) == 2


def test_pedido_antigo_e_apagado(factory: sessionmaker[Session], clean_engine: Engine) -> None:
    _stage(factory, "velho", at=T0 - timedelta(days=31))
    _stage(factory, "novo", at=T0)

    removed = PostgresNotificationOutbox(factory).purge_created_before(T0 - timedelta(days=30))

    assert removed == 1
    assert _count(clean_engine) == 1
