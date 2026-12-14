"""Aviso entre as instancias do chat-api pelo PostgreSQL do Chat (pesquisa R2).

- `PostgresRealtimeNotifier` envia o aviso com `pg_notify('chat_realtime', ...)` na
  transacao da sessao recebida: o PostgreSQL so o entrega depois do commit e nunca o
  entrega se a transacao for desfeita.
- `PostgresRealtimeListener` escuta o canal com `LISTEN chat_realtime` numa conexao
  assincrona propria do psycopg 3, fora do pool do SQLAlchemy, e entrega cada aviso ao
  tratador. Se a conexao cair, reconecta com espera crescente. A conexao precisa ser
  direta ao PostgreSQL: um pooler em modo de transacao nao entrega os avisos.

O aviso leva so identificadores e o de correlacao: o `NOTIFY` aceita ate 8.000 bytes.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import Any

import psycopg
from sqlalchemy import text
from sqlalchemy.orm import Session

from chat_api.infrastructure.realtime.realtime_log import RealtimeLog

CHANNEL = "chat_realtime"
NOTICE_MESSAGE = "message"
NOTICE_CLOSE_USER = "closeUser"
# SPEC-031: a mensagem mudou (edicao ou exclusao), com os mesmos campos de `message`.
NOTICE_MESSAGE_UPDATED = "messageUpdated"
MIN_BACKOFF_SECONDS = 1.0
MAX_BACKOFF_SECONDS = 30.0

NoticeHandler = Callable[[dict[str, Any]], Awaitable[None]]


class PostgresRealtimeNotifier:
    """Envia o aviso na transacao da sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def notify_message(
        self, conversation_id: str, message_id: str, correlation_id: str | None
    ) -> None:
        self._notify(
            {
                "type": NOTICE_MESSAGE,
                "conversationId": conversation_id,
                "messageId": message_id,
                "correlationId": correlation_id,
            }
        )

    def notify_close_user(self, user_id: str, reason: str, correlation_id: str | None) -> None:
        self._notify(
            {
                "type": NOTICE_CLOSE_USER,
                "userId": user_id,
                "reason": reason,
                "correlationId": correlation_id,
            }
        )

    def notify_message_updated(
        self, conversation_id: str, message_id: str, correlation_id: str | None
    ) -> None:
        self._notify(
            {
                "type": NOTICE_MESSAGE_UPDATED,
                "conversationId": conversation_id,
                "messageId": message_id,
                "correlationId": correlation_id,
            }
        )

    def _notify(self, payload: dict[str, Any]) -> None:
        self._session.execute(
            text("SELECT pg_notify(:channel, :payload)"),
            {"channel": CHANNEL, "payload": json.dumps(payload, separators=(",", ":"))},
        )


def libpq_dsn(database_url: str) -> str:
    """A URL do SQLAlchemy (`postgresql+psycopg://`) na forma que o psycopg aceita."""

    for prefix in ("postgresql+psycopg://", "postgresql+psycopg2://"):
        if database_url.startswith(prefix):
            return "postgresql://" + database_url.removeprefix(prefix)
    return database_url


class PostgresRealtimeListener:
    """Escuta o canal `chat_realtime` e entrega cada aviso, em ordem, ao tratador."""

    def __init__(
        self,
        database_url: str,
        handler: NoticeHandler,
        *,
        log: RealtimeLog | None = None,
        min_backoff_seconds: float = MIN_BACKOFF_SECONDS,
        max_backoff_seconds: float = MAX_BACKOFF_SECONDS,
    ) -> None:
        self._dsn = libpq_dsn(database_url)
        self._handler = handler
        self._log = log or RealtimeLog()
        self._min_backoff = min_backoff_seconds
        self._max_backoff = max_backoff_seconds
        self._listening = asyncio.Event()
        self._task: asyncio.Task[None] | None = None

    @property
    def is_listening(self) -> bool:
        return self._listening.is_set()

    async def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run(), name="chat-realtime-listener")

    async def wait_until_listening(self, timeout_seconds: float = 5.0) -> None:
        await asyncio.wait_for(self._listening.wait(), timeout_seconds)

    async def stop(self) -> None:
        task, self._task = self._task, None
        if task is not None:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        self._listening.clear()

    async def _run(self) -> None:
        backoff = self._min_backoff
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(
                    self._dsn, autocommit=True
                ) as connection:
                    await connection.execute(f"LISTEN {CHANNEL}")
                    self._listening.set()
                    backoff = self._min_backoff
                    async for notice in connection.notifies():
                        await self._dispatch(notice.payload)
                # O gerador de avisos so termina com a conexao fechada.
                raise ConnectionError("Conexao da escuta encerrada.")
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - a escuta sempre tenta de novo
                self._listening.clear()
                self._log.listener_failure(
                    error_type=type(exc).__name__, retry_in_seconds=backoff
                )
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, self._max_backoff)

    async def _dispatch(self, raw_payload: str) -> None:
        try:
            payload = json.loads(raw_payload)
        except ValueError:
            self._log.notice_failure(
                correlation_id=None, notice_type=None, error_type="InvalidNotice"
            )
            return
        if not isinstance(payload, dict):
            return
        try:
            await self._handler(payload)
        except Exception as exc:  # noqa: BLE001 - um aviso com falha nao para a escuta
            self._log.notice_failure(
                correlation_id=payload.get("correlationId"),
                notice_type=payload.get("type"),
                error_type=type(exc).__name__,
            )
