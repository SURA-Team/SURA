"""Apoio dos testes dos recibos de entrega e leitura (SPEC-025).

As conversas sao abertas com a hora do banco, para a comparacao de `joined_at` com o
`created_at` das mensagens (`clock_timestamp()`) nao depender da diferenca entre o relogio
do Python e o do PostgreSQL.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import psycopg
from chat_database import postgres_url
from chat_realtime import db_now, unit_of_work
from sqlalchemy import Engine, text

from chat_api.application.ports.repositories import (
    REQUEST_STATUS_ACCEPTED,
    Repositories,
)
from chat_api.application.receipt_service import ReceiptService
from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.message import Message
from chat_api.domain.participation import LeftReason, open_period
from chat_api.infrastructure.realtime.postgres_notifier import CHANNEL, libpq_dsn


class ReceiptLogSpy:
    """`ReceiptLogPort` que guarda as chamadas."""

    def __init__(self) -> None:
        self.recorded_calls: list[dict[str, Any]] = []
        self.failed_calls: list[dict[str, Any]] = []

    def recorded(self, **fields: Any) -> None:
        self.recorded_calls.append(fields)

    def failed(self, **fields: Any) -> None:
        self.failed_calls.append(fields)


class StatusReader:
    """`RequestStatusReader` com o estado de Solicitacoes simulado (SPEC-023, #160)."""

    def __init__(self) -> None:
        self.statuses: dict[tuple[str, str], str] = {}

    def request_status(
        self, repositories: Repositories, conversation_id: str, user_id: str
    ) -> str:
        return self.statuses.get((conversation_id, user_id), REQUEST_STATUS_ACCEPTED)


def receipt_service(
    engine: Engine, reader: Any | None = None, log: ReceiptLogSpy | None = None
) -> ReceiptService:
    return ReceiptService(
        unit_of_work(engine), reader or StatusReader(), log or ReceiptLogSpy()
    )


def open_conversation(
    engine: Engine,
    conversation_type: ConversationType,
    owner: str,
    *members: str,
) -> str:
    """Conversa 1 pra 1, grupo ou canal manual com periodo vigente desde agora (banco)."""

    if conversation_type is ConversationType.DIRECT:
        shape = ConversationShape(
            type=conversation_type, direct_key="|".join(sorted((owner, *members)))
        )
    elif conversation_type is ConversationType.GROUP:
        shape = ConversationShape(type=conversation_type, name="Grupo")
    else:
        shape = ConversationShape(
            type=conversation_type, channel_kind=ChannelKind.MANUAL, name="Canal"
        )
    at = db_now(engine)
    with unit_of_work(engine)() as repos:
        conversation = repos.conversations.create(shape, owner, at)
        repos.conversations.open_participation(
            conversation.id,
            open_period(owner, at, role=ParticipantRole.OWNER, can_publish=True),
        )
        for member in members:
            repos.conversations.open_participation(conversation.id, open_period(member, at))
    return conversation.id


def send(engine: Engine, conversation_id: str, author: str, body: str = "oi") -> Message:
    with unit_of_work(engine)() as repos:
        message, _ = repos.messages.append(conversation_id, author, str(uuid.uuid4()), body)
    return message


def join(engine: Engine, conversation_id: str, user_id: str) -> None:
    at = db_now(engine)
    with unit_of_work(engine)() as repos:
        repos.conversations.open_participation(conversation_id, open_period(user_id, at))


def leave(engine: Engine, conversation_id: str, user_id: str) -> None:
    at = db_now(engine)
    with unit_of_work(engine)() as repos:
        repos.conversations.close_participation(conversation_id, user_id, at, LeftReason.LEFT)


@dataclass(frozen=True)
class ReceiptRow:
    seq: int
    delivered_at: datetime
    read_at: datetime | None


def receipts_of(engine: Engine, conversation_id: str, recipient: str) -> dict[int, ReceiptRow]:
    """Recibos de `recipient` na conversa, pelo `seq` da mensagem."""

    with engine.connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT m.seq, r.delivered_at, r.read_at
                FROM message_receipts AS r JOIN messages AS m ON m.id = r.message_id
                WHERE r.conversation_id = :c AND r.recipient_user_id = :u
                """
            ),
            {"c": conversation_id, "u": recipient},
        )
        return {row.seq: ReceiptRow(row.seq, row.delivered_at, row.read_at) for row in rows}


def count_receipts(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM message_receipts")).scalar_one()


def marks_of(engine: Engine, conversation_id: str, user_id: str) -> tuple[int, int]:
    """`(last_read_seq, delivered_seq)` do periodo vigente."""

    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT last_read_seq, delivered_seq FROM conversation_participants"
                " WHERE conversation_id = :c AND user_id = :u AND left_at IS NULL"
            ),
            {"c": conversation_id, "u": user_id},
        ).one()
        return row.last_read_seq, row.delivered_seq


class NoticeListener:
    """Escuta o canal `chat_realtime` numa conexao propria e devolve os avisos `receipts`."""

    def __init__(self) -> None:
        self._connection = psycopg.connect(libpq_dsn(postgres_url()), autocommit=True)
        self._connection.execute(f"LISTEN {CHANNEL}")

    def receipts(self, timeout: float = 0.5) -> list[dict[str, Any]]:
        notices = [
            json.loads(notice.payload)
            for notice in self._connection.notifies(timeout=timeout)
        ]
        return [n for n in notices if n.get("type") == "receipts"]

    def close(self) -> None:
        self._connection.close()
