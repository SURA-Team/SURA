"""Favoritas no caso de uso (SPEC-034, T044), com repositorios em memoria.

Ordem das conferencias ao favoritar (404 da conversa, depois 404 da mensagem), o
desfavoritar sem conferencia, a pagina com cursor, marcacoes, rotulos das conversas e
perfis resolvidos num lote so, e o log sem texto. O banco e conferido nos testes de
contrato e de integracao.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest

from chat_api.application.conversation_queries import decode_cursor, encode_cursor
from chat_api.application.errors import (
    ConversationNotFoundError,
    InvalidCursorError,
    MessageNotFoundError,
)
from chat_api.application.ports.directory import StructureRef
from chat_api.application.ports.repositories import Repositories, SavedMessagePageRecord
from chat_api.application.profile_resolver import ChatProfile
from chat_api.application.saved_message_service import (
    ACTION_FAVORITE,
    ACTION_UNFAVORITE,
    SavedMessageService,
)
from chat_api.domain.conversation import (
    ChannelKind,
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.message import Message
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import Principal
from chat_api.domain.saved_messages import CategoryRef, ViewerMarks

NOW = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)
ME = "u-1"


def _conversation(shape: ConversationShape) -> Conversation:
    return Conversation(
        id=str(uuid.uuid4()),
        shape=shape,
        created_by=ME,
        created_at=NOW,
        last_activity_at=NOW,
        last_message_at=NOW,
        last_seq=0,
    )


def _participation(user_id: str) -> Participation:
    return Participation(
        user_id=user_id, role=ParticipantRole.MEMBER, can_publish=True, joined_at=NOW
    )


def _message(conversation: Conversation, author: str, minutes: int) -> Message:
    return Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation.id,
        seq=minutes,
        author_user_id=author,
        client_message_id=str(uuid.uuid4()),
        body="texto que nunca vai ao log",
        created_at=NOW + timedelta(minutes=minutes),
    )


@dataclass
class FakeConversations:
    conversations: dict[str, Conversation] = field(default_factory=dict)
    current: dict[str, list[Participation]] = field(default_factory=dict)
    all_periods: dict[str, list[Participation]] = field(default_factory=dict)

    def get(self, conversation_id: str) -> Conversation | None:
        return self.conversations.get(conversation_id)

    def get_current_participation(self, conversation_id: str, user_id: str):  # type: ignore[no-untyped-def]
        return next(
            (p for p in self.current.get(conversation_id, []) if p.user_id == user_id), None
        )

    def current_participations_for(self, conversation_ids: list[str]):  # type: ignore[no-untyped-def]
        return {cid: self.current.get(cid, []) for cid in conversation_ids}

    def list_participations(self, conversation_id: str) -> list[Participation]:
        return self.all_periods.get(conversation_id, self.current.get(conversation_id, []))


@dataclass
class FakeSaved:
    favorites: list[Message] = field(default_factory=list)
    marks: dict[str, ViewerMarks] = field(default_factory=dict)
    added: list[tuple[str, str]] = field(default_factory=list)
    removed: list[tuple[str, str]] = field(default_factory=list)
    list_calls: list[Any] = field(default_factory=list)

    def add_favorite(self, user_id: str, message: Message) -> None:
        self.added.append((user_id, message.id))

    def remove_favorite(self, user_id: str, message_id: str) -> None:
        self.removed.append((user_id, message_id))

    def list_favorites(self, user_id, after, limit) -> SavedMessagePageRecord:  # type: ignore[no-untyped-def]
        self.list_calls.append((user_id, after, limit))
        ordered = sorted(
            self.favorites, key=lambda m: (m.created_at, uuid.UUID(m.id)), reverse=True
        )
        if after is not None:
            at, mid = after
            ordered = [m for m in ordered if (m.created_at, uuid.UUID(m.id)) < (at, uuid.UUID(mid))]
        return SavedMessagePageRecord(tuple(ordered[:limit]), len(ordered) > limit)

    def count_favorites(self, user_id: str) -> int:
        return len(self.favorites)

    def marks_for(self, user_id: str, message_ids: Sequence[str]) -> dict[str, ViewerMarks]:
        return {k: v for k, v in self.marks.items() if k in message_ids}


@dataclass
class FakeReader:
    readable: dict[str, Message] = field(default_factory=dict)

    def readable_message(self, conversation_id, message_id, user_id):  # type: ignore[no-untyped-def]
        message = self.readable.get(message_id)
        if message is None or message.conversation_id != conversation_id:
            return None
        return message


@dataclass
class FakeProfiles:
    calls: list[list[str]] = field(default_factory=list)
    property_calls: list[list[str]] = field(default_factory=list)

    def resolve(self, ids, *, access_token, correlation_id):  # type: ignore[no-untyped-def]
        self.calls.append(list(ids))
        return {uid: ChatProfile(id=uid, name=f"Nome {uid}", status="active") for uid in ids}

    def properties(self, ids, correlation_id):  # type: ignore[no-untyped-def]
        self.property_calls.append(list(ids))
        return {pid: StructureRef(pid, f"Hotel {pid}", "active") for pid in ids}


@dataclass
class FakeLog:
    records: list[dict[str, Any]] = field(default_factory=list)

    def saved_message_changed(self, **fields: Any) -> None:
        self.records.append(fields)


class World:
    def __init__(self) -> None:
        self.conversations = FakeConversations()
        self.saved = FakeSaved()
        self.reader = FakeReader()
        self.profiles = FakeProfiles()
        self.log = FakeLog()
        self.service = SavedMessageService(self.unit_of_work, self.profiles, self.log)  # type: ignore[arg-type]

    @contextmanager
    def unit_of_work(self) -> Iterator[Repositories]:
        yield SimpleNamespace(  # type: ignore[misc]
            conversations=self.conversations,
            saved_messages=self.saved,
            message_reader=self.reader,
        )

    def add(self, shape: ConversationShape, *members: str) -> Conversation:
        conversation = _conversation(shape)
        self.conversations.conversations[conversation.id] = conversation
        self.conversations.current[conversation.id] = [_participation(u) for u in members]
        return conversation


GROUP = ConversationShape(type=ConversationType.GROUP, name="Recepção")
PRINCIPAL = Principal(user_id=ME, permissions=())


def test_favoritar_grava_e_registra_so_identificadores() -> None:
    world = World()
    group = world.add(GROUP, ME, "u-2")
    message = _message(group, "u-2", 1)
    world.reader.readable[message.id] = message

    world.service.favorite_message(PRINCIPAL, group.id, message.id, correlation_id="c-1")

    assert world.saved.added == [(ME, message.id)]
    assert world.log.records == [
        {
            "correlation_id": "c-1",
            "action": ACTION_FAVORITE,
            "conversation_id": group.id,
            "message_id": message.id,
        }
    ]
    assert message.body not in repr(world.log.records)


@pytest.mark.parametrize("who", ["nunca participou", "saiu", "inexistente"])
def test_conversa_que_nao_ve_hoje_e_404_da_conversa_antes_da_mensagem(who: str) -> None:
    world = World()
    group = world.add(GROUP, "u-2")
    conversation_id = str(uuid.uuid4()) if who == "inexistente" else group.id
    if who == "saiu":
        world.conversations.all_periods[group.id] = [_participation(ME)]

    with pytest.raises(ConversationNotFoundError):
        world.service.favorite_message(
            PRINCIPAL, conversation_id, str(uuid.uuid4()), correlation_id=None
        )
    assert world.saved.added == []
    assert world.log.records == []


def test_mensagem_que_nao_le_e_404_da_mensagem() -> None:
    world = World()
    group = world.add(GROUP, ME)
    other = world.add(GROUP, ME)
    elsewhere = _message(other, ME, 1)
    world.reader.readable[elsewhere.id] = elsewhere

    for message_id in (str(uuid.uuid4()), elsewhere.id):
        with pytest.raises(MessageNotFoundError):
            world.service.favorite_message(PRINCIPAL, group.id, message_id, correlation_id=None)
    assert world.saved.added == []


def test_desfavoritar_nao_confere_nada() -> None:
    world = World()

    world.service.unfavorite_message(PRINCIPAL, "conv-x", "msg-x", correlation_id=None)

    assert world.saved.removed == [(ME, "msg-x")]
    assert world.log.records[0]["action"] == ACTION_UNFAVORITE


def test_pagina_com_cursor_marcacoes_rotulos_e_perfis_num_lote() -> None:
    world = World()
    group = world.add(GROUP, ME, "u-2")
    direct = world.add(
        ConversationShape(type=ConversationType.DIRECT, direct_key=f"{ME}:u-3"), ME, "u-3"
    )
    channel = world.add(
        ConversationShape(
            type=ConversationType.CHANNEL, channel_kind=ChannelKind.PROPERTY, property_id="p-1"
        ),
        ME,
    )
    oldest = _message(group, ME, 1)
    middle = _message(direct, "u-3", 2)
    newest = _message(channel, "u-2", 3)
    world.saved.favorites = [oldest, middle, newest]
    marks = ViewerMarks(favorite=True, categories=(CategoryRef("cat-1", "Escalas"),))
    world.saved.marks = {newest.id: marks, middle.id: ViewerMarks(favorite=True)}

    page = world.service.list_favorite_messages(
        PRINCIPAL, cursor=None, limit=2, access_token="t", correlation_id=None
    )

    assert [item.message.message for item in page.items] == [newest, middle]
    assert page.total_count == 3
    assert decode_cursor(page.next_cursor, 2) == (middle.created_at, middle.id)
    assert page.items[0].marks == marks
    assert page.items[0].conversation.property.name == "Hotel p-1"
    assert page.items[1].conversation.counterpart.id == "u-3"
    assert page.items[1].conversation.type is ConversationType.DIRECT
    # Autores e colega num lote so; propriedades em outro.
    assert world.profiles.calls == [["u-2", "u-3"]]
    assert world.profiles.property_calls == [["p-1"]]

    last = world.service.list_favorite_messages(
        PRINCIPAL, cursor=page.next_cursor, limit=2, access_token="t", correlation_id=None
    )

    assert [item.message.message for item in last.items] == [oldest]
    assert last.next_cursor is None
    # A propria mensagem leva `clientMessageId`; a dos outros, nao.
    assert last.items[0].message.show_client_message_id is True
    assert page.items[0].message.show_client_message_id is False
    assert last.items[0].conversation.name == "Recepção"


def test_colega_da_1_pra_1_vem_do_historico_sem_periodo_vigente() -> None:
    world = World()
    direct = world.add(
        ConversationShape(type=ConversationType.DIRECT, direct_key=f"{ME}:u-3"), ME
    )
    world.conversations.all_periods[direct.id] = [_participation(ME), _participation("u-3")]
    world.saved.favorites = [_message(direct, ME, 1)]

    page = world.service.list_favorite_messages(
        PRINCIPAL, cursor=None, limit=30, access_token=None, correlation_id=None
    )

    assert page.items[0].conversation.counterpart.id == "u-3"


def test_lista_vazia_nao_resolve_perfis() -> None:
    world = World()

    page = world.service.list_favorite_messages(
        PRINCIPAL, cursor=None, limit=30, access_token=None, correlation_id=None
    )

    assert (page.items, page.next_cursor, page.total_count) == ((), None, 0)
    assert world.profiles.calls == []


@pytest.mark.parametrize(
    "cursor",
    ["lixo", encode_cursor(NOW, "nao-e-uuid", 30), encode_cursor(NOW, str(uuid.uuid4()), 10)],
)
def test_cursor_invalido_ou_de_outro_limit(cursor: str) -> None:
    world = World()

    with pytest.raises(InvalidCursorError):
        world.service.list_favorite_messages(
            PRINCIPAL, cursor=cursor, limit=30, access_token=None, correlation_id=None
        )
    assert world.saved.list_calls == []
