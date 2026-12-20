"""Aviso entre as instancias do chat-api pelo PostgreSQL do Chat (pesquisa R2).

- `PostgresRealtimeNotifier` envia o aviso com `pg_notify('chat_realtime', ...)` na
  transacao da sessao recebida: o PostgreSQL so o entrega depois do commit e nunca o
  entrega se a transacao for desfeita.
- `PostgresRealtimeListener` escuta o canal com `LISTEN chat_realtime` numa conexao
  assincrona propria do psycopg 3, fora do pool do SQLAlchemy, e entrega cada aviso ao
  tratador. Se a conexao cair, reconecta com espera crescente. A conexao precisa ser
  direta ao PostgreSQL: um pooler em modo de transacao nao entrega os avisos.

Fila por conversa (pesquisa R5): o aviso `message` entra na fila da conversa dele, e cada
fila e tratada numa tarefa propria, em ordem. Uma conversa lenta (consulta ao Servico de
Usuarios ou socket lento) segura so as mensagens dela, e as outras conversas seguem. O
aviso `closeUser` e tratado na hora, em serie com a leitura: as mensagens avisadas depois
dele ja nao encontram as conexoes do colaborador inativado (FR-008).

O aviso leva so identificadores e o de correlacao: o `NOTIFY` aceita ate 8.000 bytes.
"""

from __future__ import annotations

import asyncio
import json
from collections import deque
from collections.abc import Awaitable, Callable
from typing import Any

import psycopg
from sqlalchemy import text
from sqlalchemy.orm import Session

from chat_api.infrastructure.realtime.realtime_log import RealtimeLog

CHANNEL = "chat_realtime"
NOTICE_MESSAGE = "message"
NOTICE_CLOSE_USER = "closeUser"
NOTICE_PINNED_MESSAGES = "pinnedMessages"
# SPEC-031: a mensagem mudou (edicao ou exclusao), com os mesmos campos de `message`.
NOTICE_MESSAGE_UPDATED = "messageUpdated"
# SPEC-025: recibos de um destinatario mudaram num intervalo de `seq` (data-model).
NOTICE_RECEIPTS = "receipts"
# SPEC-027: a presenca de um colaborador pode ter mudado; leva so o identificador (D6).
NOTICE_PRESENCE = "presence"
# SPEC-030: as reacoes de uma mensagem mudaram (pesquisa R2).
NOTICE_REACTIONS = "reactionsUpdated"
# SPEC-028: o contador ou o silencio de uma conversa mudou para um colaborador (pesquisa R3).
NOTICE_NOTIFICATION_STATE = "notificationState"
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

    def notify_pinned_messages(self, conversation_id: str, correlation_id: str | None) -> None:
        """As fixadas da conversa mudaram (SPEC-034): cada instancia monta a lista por
        destinatario e envia `conversation.pinnedMessagesUpdated`."""

        self._notify(
            {
                "type": NOTICE_PINNED_MESSAGES,
                "conversationId": conversation_id,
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

    def notify_receipts(
        self,
        conversation_id: str,
        recipient_id: str,
        from_seq: int,
        to_seq: int,
        correlation_id: str | None,
    ) -> None:
        self._notify(
            {
                "type": NOTICE_RECEIPTS,
                "conversationId": conversation_id,
                "recipientId": recipient_id,
                "fromSeq": from_seq,
                "toSeq": to_seq,
                "correlationId": correlation_id,
            }
        )

    def notify_presence(self, user_id: str, correlation_id: str | None) -> None:
        """A presenca do colaborador pode ter mudado (SPEC-027, R4): cada instancia rele o
        estado e entrega so as conexoes que o assinam."""

        self._notify(
            {"type": NOTICE_PRESENCE, "userId": user_id, "correlationId": correlation_id}
        )

    def notify_reactions(
        self,
        conversation_id: str,
        message_id: str,
        actor_user_id: str,
        emoji: str | None,
        correlation_id: str | None,
    ) -> None:
        """Aviso `reactionsUpdated` (SPEC-030, R2): cada instancia le as contagens e envia
        `message.reactionsUpdated`. O emoji vai no aviso entre instancias, nunca a log."""

        self._notify(
            {
                "type": NOTICE_REACTIONS,
                "conversationId": conversation_id,
                "messageId": message_id,
                "actorUserId": actor_user_id,
                "emoji": emoji,
                "correlationId": correlation_id,
            }
        )

    def notify_notification_state(
        self, user_id: str, conversation_id: str, correlation_id: str | None
    ) -> None:
        """SPEC-028 (pesquisa R3): cada instancia envia `notificationState.updated` so as
        conexoes de `user_id`."""

        self._notify(
            {
                "type": NOTICE_NOTIFICATION_STATE,
                "userId": user_id,
                "conversationId": conversation_id,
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


def notice_queue_key(payload: dict[str, Any]) -> str | None:
    """A fila do aviso: a conversa, para `message` e `receipts` (SPEC-025, decisao D15:
    o recibo chega ao autor em ordem, depois do `message.created`), para
    `reactionsUpdated` (SPEC-030, R2: as mudancas da mesma mensagem chegam em ordem) e,
    por colaborador, para `notificationState` (SPEC-028: cada aviso le o estado da hora, e
    o ultimo entregue e o mais novo); `None` trata o aviso na hora."""

    if payload.get("type") == NOTICE_NOTIFICATION_STATE and isinstance(
        payload.get("userId"), str
    ):
        return f"{NOTICE_NOTIFICATION_STATE}:{payload['userId']}"
    conversation_id = payload.get("conversationId")
    if payload.get("type") in (NOTICE_MESSAGE, NOTICE_RECEIPTS, NOTICE_REACTIONS) and isinstance(
        conversation_id, str
    ):
        return conversation_id
    return None


class PostgresRealtimeListener:
    """Escuta o canal `chat_realtime` e entrega cada aviso ao tratador.

    Os avisos da mesma conversa chegam ao tratador em ordem, um de cada vez; os de
    conversas diferentes, ao mesmo tempo.
    """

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
        self._queues: dict[str, deque[dict[str, Any]]] = {}
        self._workers: set[asyncio.Task[None]] = set()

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
        workers, self._workers = list(self._workers), set()
        for worker in workers:
            worker.cancel()
        await asyncio.gather(*workers, return_exceptions=True)
        self._queues.clear()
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
        key = notice_queue_key(payload)
        if key is None:
            await self._handle(payload)
            return
        queue = self._queues.get(key)
        if queue is not None:
            # A fila da conversa ja tem tarefa: o aviso espera os anteriores.
            queue.append(payload)
            return
        self._queues[key] = deque([payload])
        worker = asyncio.create_task(self._drain(key), name="chat-realtime-conversation")
        self._workers.add(worker)
        worker.add_done_callback(self._workers.discard)

    async def _drain(self, key: str) -> None:
        """Trata a fila da conversa em ordem e a remove quando esvazia."""

        queue = self._queues[key]
        try:
            while queue:
                await self._handle(queue.popleft())
        finally:
            # Sem espera entre a fila vazia e a remocao: nenhum aviso fica sem tarefa.
            if self._queues.get(key) is queue:
                del self._queues[key]

    async def _handle(self, payload: dict[str, Any]) -> None:
        try:
            await self._handler(payload)
        except Exception as exc:  # noqa: BLE001 - um aviso com falha nao para a escuta
            self._log.notice_failure(
                correlation_id=payload.get("correlationId"),
                notice_type=payload.get("type"),
                error_type=type(exc).__name__,
            )
