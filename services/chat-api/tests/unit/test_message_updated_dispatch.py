"""Distribuicao do `message.updated` com dubles (SPEC-031, T016; pesquisa R6 e R8).

Sem banco: confere o despacho do aviso `messageUpdated` por `MessageFanout.on_notice`, a
escolha dos destinatarios pelo envio da mensagem, a montagem por destinatario e o log com o
tipo do aviso. A entrega depois do commit e o filtro `joined_at` no banco ficam no teste
de integracao (T018).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from chat_realtime import run_async
from fake_websocket import FakeWebSocket

from chat_api.api.schemas.messages import (
    connection_closing_event,
    message_created_event,
    message_updated_event,
)
from chat_api.application.message_fanout import MessageFanout
from chat_api.application.message_updated_fanout import MessageUpdatedFanout
from chat_api.application.ports.realtime import RealtimeConnection
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.message import Message
from chat_api.infrastructure.realtime.connection_registry import (
    InMemoryConnectionRegistry,
)

NOW = datetime.now(UTC)
MESSAGE = Message(
    id=str(uuid.uuid4()),
    conversation_id=str(uuid.uuid4()),
    seq=3,
    author_user_id="u-1",
    client_message_id=str(uuid.uuid4()),
    body="texto editado",
    created_at=NOW - timedelta(minutes=2),
    edited_at=NOW,
)


@dataclass
class _Messages:
    def get(self, message_id: str) -> Message | None:
        return MESSAGE if message_id == MESSAGE.id else None

    # SPEC-030 (T051): a mensagem deste teste nao abre thread.
    def thread_summaries(self, *_args: Any) -> dict[str, Any]:
        return {}


@dataclass
class _Realtime:
    # Quem entrou ate o envio; `u-3` entrou depois.
    joined_by_sent: set[str] = field(default_factory=lambda: {"u-1", "u-2"})
    asked: list[tuple[str, list[str], datetime]] = field(default_factory=list)

    def current_participants_joined_by(
        self, conversation_id: str, user_ids: Sequence[str], sent_at: datetime
    ) -> set[str]:
        self.asked.append((conversation_id, list(user_ids), sent_at))
        return {u for u in user_ids if u in self.joined_by_sent}


@dataclass
class _LinkPreviews:
    # SPEC-032: a mensagem deste teste nao tem previa de link.
    def for_messages(self, message_ids: Sequence[str]) -> dict[str, Any]:
        return {}


@dataclass
class _Repos:
    messages: _Messages = field(default_factory=_Messages)
    realtime: _Realtime = field(default_factory=_Realtime)
    link_previews: _LinkPreviews = field(default_factory=_LinkPreviews)


class _Profiles:
    def resolve(
        self, ids: Sequence[str], *, access_token: str | None, correlation_id: str | None
    ) -> dict[str, ChatProfile]:
        return {i: ChatProfile(id=i, name="Ana Souza", status="active") for i in ids}


@dataclass
class _Log:
    lines: list[dict[str, Any]] = field(default_factory=list)

    def fanout(self, **kwargs: Any) -> None:
        self.lines.append(kwargs)

    def fanout_skipped(self, **kwargs: Any) -> None:
        self.lines.append({"skipped": True, **kwargs})


def _setup() -> tuple[MessageFanout, InMemoryConnectionRegistry, _Repos, _Log]:
    repos = _Repos()

    @contextmanager
    def unit_of_work() -> Iterator[_Repos]:
        yield repos

    registry = InMemoryConnectionRegistry(
        concurrency=10, timeout_seconds=2, closing_event=connection_closing_event
    )
    log = _Log()
    updated = MessageUpdatedFanout(
        unit_of_work,  # type: ignore[arg-type]
        _Profiles(),  # type: ignore[arg-type]
        registry,
        message_updated_event,
        log,
    )
    fanout = MessageFanout(
        unit_of_work,  # type: ignore[arg-type]
        _Profiles(),  # type: ignore[arg-type]
        registry,
        message_created_event,
        log,
        updated=updated,
    )
    return fanout, registry, repos, log


def _connect(registry: InMemoryConnectionRegistry, user_id: str) -> FakeWebSocket:
    socket = FakeWebSocket()
    registry.register(
        RealtimeConnection(
            connection_id=str(uuid.uuid4()),
            user_id=user_id,
            session_id=f"sessao-{uuid.uuid4()}",
            expires_at=NOW + timedelta(minutes=15),
            socket=socket,
        )
    )
    return socket


def _notice(**overrides: Any) -> dict[str, Any]:
    return {
        "type": "messageUpdated",
        "conversationId": MESSAGE.conversation_id,
        "messageId": MESSAGE.id,
        "correlationId": "corr-1",
        **overrides,
    }


def test_aviso_vai_a_quem_entrou_ate_o_envio_com_os_campos_do_autor_so_para_ele() -> None:
    fanout, registry, repos, log = _setup()
    author_a, author_b = _connect(registry, "u-1"), _connect(registry, "u-1")
    member, late = _connect(registry, "u-2"), _connect(registry, "u-3")

    run_async(fanout.on_notice(_notice()))

    # As duas conexoes de quem mudou recebem (FR-007); quem entrou depois, nao (DEC-017 q3).
    for socket in (author_a, author_b):
        [event] = socket.events("message.updated")
        assert event["data"]["message"]["clientMessageId"] == MESSAGE.client_message_id
        assert "editableUntil" in event["data"]["message"]
        assert event["data"]["message"]["editedAt"]
    [event] = member.events("message.updated")
    assert "clientMessageId" not in event["data"]["message"]
    assert "editableUntil" not in event["data"]["message"]
    assert late.sent == []
    # O corte e o envio da mensagem.
    assert repos.realtime.asked[0][2] == MESSAGE.created_at
    # Log com o tipo do aviso e sem texto.
    assert log.lines == [
        {
            "correlation_id": "corr-1",
            "conversation_id": MESSAGE.conversation_id,
            "connections": 3,
            "failures": 0,
            "notice_type": "messageUpdated",
        }
    ]
    assert MESSAGE.body not in repr(log.lines)


def test_sem_conexao_local_nada_e_lido() -> None:
    fanout, _, repos, log = _setup()

    run_async(fanout.on_notice(_notice()))

    assert repos.realtime.asked == []
    assert log.lines == []


def test_aviso_sem_identificadores_ou_de_outra_conversa_e_ignorado() -> None:
    fanout, registry, _, log = _setup()
    socket = _connect(registry, "u-2")

    run_async(fanout.on_notice(_notice(messageId=None)))
    run_async(fanout.on_notice(_notice(conversationId=str(uuid.uuid4()))))
    run_async(fanout.on_notice(_notice(messageId=str(uuid.uuid4()))))

    assert socket.sent == []
    assert log.lines == []


def test_sem_a_distribuicao_da_031_o_aviso_e_ignorado() -> None:
    _, registry, _, log = _setup()
    socket = _connect(registry, "u-2")
    plain = MessageFanout(
        lambda: None,  # type: ignore[arg-type,return-value]
        _Profiles(),  # type: ignore[arg-type]
        registry,
        message_created_event,
        log,
    )

    run_async(plain.on_notice(_notice()))

    assert socket.sent == []
