"""Apoio aos testes das mensagens e do tempo real (SPEC-024).

- `run_async`: roda uma corrotina num laco de eventos com seletor, o unico que o psycopg
  assincrono aceita no Windows; no Linux, e o laco padrao.
- `create_group` e `add_member`: montam conversas direto pelos repositorios.
- `open_ticket`, `realtime_path` e `receive_json_within`: abrem a conexao em tempo real
  pelo cliente de teste e leem um evento com prazo, para um evento que nao chega falhar o
  teste em vez de trava-lo.
"""

from __future__ import annotations

import asyncio
import json
import sys
from collections.abc import Coroutine
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

import anyio
from chat_app import ChatTestApp, jwt_headers
from sqlalchemy import Engine, text
from starlette.testclient import WebSocketTestSession

from chat_api.domain.conversation import (
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.member import MemberState, MemberStatus
from chat_api.domain.participation import open_period
from chat_api.infrastructure.database import create_session_factory
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork


def run_async[T](coroutine: Coroutine[Any, Any, T]) -> T:
    if sys.platform == "win32":
        return asyncio.run(coroutine, loop_factory=asyncio.SelectorEventLoop)
    return asyncio.run(coroutine)


def unit_of_work(engine: Engine) -> PostgresUnitOfWork:
    return PostgresUnitOfWork(create_session_factory(engine))


def now() -> datetime:
    return datetime.now(UTC)


def add_active_member(engine: Engine, user_id: str, property_id: str | None = None) -> None:
    with unit_of_work(engine)() as repos:
        repos.members.save(user_id, MemberState(MemberStatus.ACTIVE, property_id, now()), now())


def create_group(engine: Engine, owner: str, *members: str, name: str = "Grupo") -> str:
    """Grupo com o dono e os membros, todos com periodo vigente desde agora."""

    at = now()
    with unit_of_work(engine)() as repos:
        conversation = repos.conversations.create(
            ConversationShape(type=ConversationType.GROUP, name=name), owner, at
        )
        repos.conversations.open_participation(
            conversation.id, open_period(owner, at, role=ParticipantRole.OWNER)
        )
        for member in members:
            repos.conversations.open_participation(conversation.id, open_period(member, at))
    return conversation.id


def db_now(engine: Engine) -> datetime:
    """Hora do banco: a mesma base de `messages.created_at` (`clock_timestamp()`)."""

    with engine.connect() as connection:
        return connection.execute(text("SELECT clock_timestamp()")).scalar_one()


def add_member(engine: Engine, conversation_id: str, user_id: str) -> None:
    """Entrada com a hora do banco, para a comparacao com as mensagens nao depender da
    diferenca entre o relogio do Python e o do PostgreSQL (alguns milissegundos no
    PostgreSQL portatil do Windows)."""

    at = db_now(engine)
    with unit_of_work(engine)() as repos:
        repos.conversations.open_participation(conversation_id, open_period(user_id, at))


TICKETS = "/api/v1/chat/realtime/tickets"
RECEIVE_SECONDS = 5.0


def open_ticket(app: ChatTestApp, user_id: str, **claims: Any) -> dict[str, Any]:
    response = app.client.post(TICKETS, headers=jwt_headers(user_id, **claims))
    assert response.status_code == 201, response.text
    return response.json()["data"]


def realtime_path(url: str) -> str:
    """Caminho e consulta da `url` do ticket, para o cliente de teste."""

    parts = urlsplit(url)
    return f"{parts.path}?{parts.query}"


def connect(app: ChatTestApp, user_id: str, **claims: Any) -> WebSocketTestSession:
    """Pede o ticket e devolve a conexao, para usar com `with`."""

    return app.client.websocket_connect(realtime_path(open_ticket(app, user_id, **claims)["url"]))


def receive_json_within(
    websocket: WebSocketTestSession, seconds: float = RECEIVE_SECONDS
) -> dict[str, Any]:
    """O proximo evento da conexao; falha se nada chegar no prazo."""

    async def receive() -> dict[str, Any]:
        with anyio.fail_after(seconds):
            return await websocket._send_rx.receive()

    message = websocket.portal.call(receive)
    websocket._raise_on_close(message)
    return json.loads(message["text"])


def wait_listening(app: ChatTestApp) -> None:
    app.run(lambda: app.realtime.listener.wait_until_listening(RECEIVE_SECONDS))
