"""Categorias no caso de uso (SPEC-034, T059), com repositorios em memoria.

A trava da pessoa antes de contar e de gravar, o limite de 20, o nome repetido pela chave
do dominio, a categoria alheia como inexistente, a ordem das conferencias ao categorizar
(conversa, mensagem, categoria) e o log sem o nome da categoria. O banco e conferido nos
testes de contrato e de integracao.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from chat_api.application.errors import (
    ConversationNotFoundError,
    InvalidCursorError,
    MessageCategoryLimitReachedError,
    MessageCategoryNameTakenError,
    MessageCategoryNotFoundError,
    MessageNotFoundError,
)
from chat_api.application.ports.repositories import (
    MessageCategoryRecord,
    Repositories,
    SavedMessagePageRecord,
)
from chat_api.application.saved_message_service import (
    ACTION_CREATE_CATEGORY,
    ACTION_DELETE_CATEGORY,
    ACTION_RENAME_CATEGORY,
    ACTION_SET_CATEGORIES,
    SavedMessageService,
)
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.message import Message
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import Principal
from chat_api.domain.saved_messages import InvalidCategoryNameError, ViewerMarks

NOW = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)
ME = "u-1"
PRINCIPAL = Principal(user_id=ME, permissions=())
GROUP = ConversationShape(type=ConversationType.GROUP, name="Recepção")


@dataclass
class FakeConversations:
    conversations: dict[str, Conversation] = field(default_factory=dict)
    current: dict[str, list[Participation]] = field(default_factory=dict)

    def get(self, conversation_id: str) -> Conversation | None:
        return self.conversations.get(conversation_id)

    def get_current_participation(self, conversation_id: str, user_id: str):  # type: ignore[no-untyped-def]
        return next(
            (p for p in self.current.get(conversation_id, []) if p.user_id == user_id), None
        )

    def current_participations_for(self, conversation_ids: list[str]):  # type: ignore[no-untyped-def]
        return {cid: self.current.get(cid, []) for cid in conversation_ids}

    def list_participations(self, conversation_id: str) -> list[Participation]:
        return self.current.get(conversation_id, [])


@dataclass
class FakeCategories:
    """Categorias por dono; registra a ordem das chamadas para conferir a trava."""

    owners: dict[str, dict[str, tuple[str, str]]] = field(default_factory=dict)
    marks: dict[str, set[str]] = field(default_factory=dict)
    messages: dict[str, list[Message]] = field(default_factory=dict)
    calls: list[str] = field(default_factory=list)

    def _mine(self, user_id: str) -> dict[str, tuple[str, str]]:
        return self.owners.setdefault(user_id, {})

    def _record(self, category_id: str, name: str) -> MessageCategoryRecord:
        return MessageCategoryRecord(
            id=category_id,
            name=name,
            messages_count=len(self.marks.get(category_id, set())),
            created_at=NOW,
        )

    def lock_owner(self, user_id: str) -> None:
        self.calls.append(f"lock:{user_id}")

    def list_categories(self, user_id: str) -> list[MessageCategoryRecord]:
        return [self._record(cid, name) for cid, (name, _) in self._mine(user_id).items()]

    def get_category(self, user_id: str, category_id: str) -> MessageCategoryRecord | None:
        found = self._mine(user_id).get(category_id)
        return self._record(category_id, found[0]) if found is not None else None

    def count_categories(self, user_id: str) -> int:
        self.calls.append("count")
        return len(self._mine(user_id))

    def create_category(self, user_id: str, name: str, name_key: str):  # type: ignore[no-untyped-def]
        self.calls.append("create")
        if any(key == name_key for _, key in self._mine(user_id).values()):
            return None
        category_id = str(uuid.uuid4())
        self._mine(user_id)[category_id] = (name, name_key)
        return self._record(category_id, name)

    def rename_category(self, user_id: str, category_id: str, name: str, name_key: str) -> bool:
        if any(
            key == name_key and cid != category_id
            for cid, (_, key) in self._mine(user_id).items()
        ):
            return False
        self._mine(user_id)[category_id] = (name, name_key)
        return True

    def delete_category(self, user_id: str, category_id: str) -> bool:
        self.marks.pop(category_id, None)
        return self._mine(user_id).pop(category_id, None) is not None

    def owned_category_ids(self, user_id: str, category_ids: Sequence[str]) -> set[str]:
        return {cid for cid in category_ids if cid in self._mine(user_id)}

    def set_message_categories(self, user_id: str, message: Message, category_ids) -> None:  # type: ignore[no-untyped-def]
        self.calls.append("set")
        for cid in self._mine(user_id):
            self.marks.setdefault(cid, set()).discard(message.id)
        for cid in category_ids:
            self.marks.setdefault(cid, set()).add(message.id)

    def list_category_messages(self, user_id, category_id, after, limit):  # type: ignore[no-untyped-def]
        items = self.messages.get(category_id, [])
        return SavedMessagePageRecord(tuple(items[:limit]), len(items) > limit)

    def count_category_messages(self, user_id: str, category_id: str) -> int:
        return len(self.messages.get(category_id, []))

    def marks_for(self, user_id: str, message_ids: Sequence[str]) -> dict[str, ViewerMarks]:
        return {}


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
    def resolve(self, ids, *, access_token, correlation_id):  # type: ignore[no-untyped-def]
        from chat_api.application.profile_resolver import ChatProfile

        return {uid: ChatProfile(id=uid, name=f"Nome {uid}", status="active") for uid in ids}

    def properties(self, ids, correlation_id):  # type: ignore[no-untyped-def]
        return {}


@dataclass
class FakeLog:
    records: list[dict[str, Any]] = field(default_factory=list)

    def saved_message_changed(self, **fields: Any) -> None:
        self.records.append(fields)

    def message_category_changed(self, **fields: Any) -> None:
        self.records.append(fields)


class World:
    def __init__(self) -> None:
        self.conversations = FakeConversations()
        self.categories = FakeCategories()
        self.reader = FakeReader()
        self.log = FakeLog()
        self.service = SavedMessageService(self.unit_of_work, FakeProfiles(), self.log)  # type: ignore[arg-type]

    @contextmanager
    def unit_of_work(self) -> Iterator[Repositories]:
        yield SimpleNamespace(  # type: ignore[misc]
            conversations=self.conversations,
            saved_messages=self.categories,
            message_reader=self.reader,
        )

    def group_with_message(self, *members: str) -> Message:
        conversation = Conversation(
            id=str(uuid.uuid4()),
            shape=GROUP,
            created_by=ME,
            created_at=NOW,
            last_activity_at=NOW,
            last_message_at=NOW,
            last_seq=1,
        )
        self.conversations.conversations[conversation.id] = conversation
        self.conversations.current[conversation.id] = [
            Participation(
                user_id=user_id, role=ParticipantRole.MEMBER, can_publish=True, joined_at=NOW
            )
            for user_id in members
        ]
        message = Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation.id,
            seq=1,
            author_user_id="u-2",
            client_message_id=str(uuid.uuid4()),
            body="texto",
            created_at=NOW,
        )
        self.reader.readable[message.id] = message
        return message

    def create(self, name: str) -> MessageCategoryRecord:
        return self.service.create_category(PRINCIPAL, name, correlation_id=None)


def test_criar_trava_a_pessoa_antes_de_contar_e_gravar_e_loga_sem_o_nome() -> None:
    world = World()

    record = world.service.create_category(PRINCIPAL, "  Escalas  ", correlation_id="c-1")

    assert record.name == "Escalas"
    assert world.categories.calls == [f"lock:{ME}", "count", "create"]
    assert world.log.records == [
        {"correlation_id": "c-1", "action": ACTION_CREATE_CATEGORY, "category_id": record.id}
    ]
    assert "Escalas" not in repr(world.log.records)


def test_a_21a_categoria_e_recusada_sem_gravar() -> None:
    world = World()
    for number in range(20):
        world.create(f"Categoria {number}")
    world.categories.calls.clear()

    with pytest.raises(MessageCategoryLimitReachedError):
        world.create("Mais uma")

    assert "create" not in world.categories.calls
    assert len(world.categories.list_categories(ME)) == 20


@pytest.mark.parametrize("name", ["escalas", "ESCALAS", "Escalas  ", "Ｅｓｃａｌａｓ"])
def test_nome_repetido_pela_chave_do_dominio(name: str) -> None:
    world = World()
    world.create("Escalas")

    with pytest.raises(MessageCategoryNameTakenError):
        world.create(name)


def test_nome_com_acento_e_outro_nome() -> None:
    world = World()
    world.create("Escalas")

    assert world.create("Escalás").name == "Escalás"


@pytest.mark.parametrize("name", ["   ", "a" * 41, "Escalas\nsemana"])
def test_nome_invalido_e_recusado_antes_de_abrir_a_transacao(name: str) -> None:
    world = World()

    with pytest.raises(InvalidCategoryNameError):
        world.create(name)

    assert world.categories.calls == []


def test_renomear_para_o_mesmo_nome_ou_outra_caixa_e_aceito() -> None:
    world = World()
    category = world.create("Escalas")

    same = world.service.rename_category(PRINCIPAL, category.id, "Escalas", correlation_id=None)
    upper = world.service.rename_category(PRINCIPAL, category.id, "ESCALAS", correlation_id=None)

    assert (same.id, same.name) == (category.id, "Escalas")
    assert upper.name == "ESCALAS"
    assert world.log.records[-1] == {
        "correlation_id": None,
        "action": ACTION_RENAME_CATEGORY,
        "category_id": category.id,
    }


def test_renomear_para_o_nome_de_outra_e_recusado() -> None:
    world = World()
    world.create("Escalas")
    other = world.create("Fornecedores")

    with pytest.raises(MessageCategoryNameTakenError):
        world.service.rename_category(PRINCIPAL, other.id, " escalas", correlation_id=None)


def test_renomear_mantem_a_contagem() -> None:
    world = World()
    category = world.create("Escalas")
    world.categories.marks[category.id] = {"m-1", "m-2"}

    renamed = world.service.rename_category(PRINCIPAL, category.id, "Plantões", correlation_id=None)

    assert renamed.messages_count == 2


def test_categoria_de_outra_pessoa_e_inexistente_em_todas_as_operacoes() -> None:
    world = World()
    message = world.group_with_message(ME, "u-2")
    of_other = world.categories.create_category("u-2", "Escalas", "escalas").id

    for target in (of_other, str(uuid.uuid4())):
        with pytest.raises(MessageCategoryNotFoundError):
            world.service.rename_category(PRINCIPAL, target, "Outro", correlation_id=None)
        with pytest.raises(MessageCategoryNotFoundError):
            world.service.delete_category(PRINCIPAL, target, correlation_id=None)
        with pytest.raises(MessageCategoryNotFoundError):
            world.service.list_category_messages(
                PRINCIPAL, target, cursor=None, limit=30, access_token=None, correlation_id=None
            )
        with pytest.raises(MessageCategoryNotFoundError):
            world.service.set_message_categories(
                PRINCIPAL, message.conversation_id, message.id, [target], correlation_id=None
            )

    assert world.categories.get_category("u-2", of_other) is not None
    assert "set" not in world.categories.calls
    assert world.log.records == []


def test_excluir_trava_e_loga() -> None:
    world = World()
    category = world.create("Escalas")
    world.categories.calls.clear()

    world.service.delete_category(PRINCIPAL, category.id, correlation_id="c-2")

    assert world.categories.calls == [f"lock:{ME}"]
    assert world.categories.list_categories(ME) == []
    assert world.log.records[-1]["action"] == ACTION_DELETE_CATEGORY


def test_categorizar_substitui_o_conjunto_e_loga_so_identificadores() -> None:
    world = World()
    message = world.group_with_message(ME, "u-2")
    a, b = world.create("A").id, world.create("B").id

    world.service.set_message_categories(
        PRINCIPAL, message.conversation_id, message.id, [a, b], correlation_id=None
    )
    world.service.set_message_categories(
        PRINCIPAL, message.conversation_id, message.id, [b], correlation_id="c-3"
    )

    assert world.categories.marks == {a: set(), b: {message.id}}
    assert world.log.records[-1] == {
        "correlation_id": "c-3",
        "action": ACTION_SET_CATEGORIES,
        "conversation_id": message.conversation_id,
        "message_id": message.id,
    }


@pytest.mark.parametrize("who", ["nunca participou", "inexistente"])
def test_categorizar_confere_a_conversa_antes_da_mensagem_e_da_categoria(who: str) -> None:
    world = World()
    message = world.group_with_message("u-2")
    conversation_id = str(uuid.uuid4()) if who == "inexistente" else message.conversation_id

    with pytest.raises(ConversationNotFoundError):
        world.service.set_message_categories(
            PRINCIPAL, conversation_id, message.id, ["nao-existe"], correlation_id=None
        )
    assert world.categories.calls == []


def test_categorizar_confere_a_mensagem_antes_da_categoria() -> None:
    world = World()
    message = world.group_with_message(ME)

    with pytest.raises(MessageNotFoundError):
        world.service.set_message_categories(
            PRINCIPAL, message.conversation_id, str(uuid.uuid4()), ["nao-existe"], correlation_id=None
        )
    assert world.categories.calls == []


def test_lista_da_categoria_com_total_e_cursor() -> None:
    world = World()
    message = world.group_with_message(ME, "u-2")
    category = world.create("Escalas")
    world.categories.messages[category.id] = [message]

    page = world.service.list_category_messages(
        PRINCIPAL, category.id, cursor=None, limit=30, access_token=None, correlation_id=None
    )

    assert [item.message.message for item in page.items] == [message]
    assert (page.total_count, page.next_cursor) == (1, None)
    assert page.items[0].conversation.name == "Recepção"


def test_cursor_invalido_na_lista_da_categoria() -> None:
    world = World()
    category = world.create("Escalas")

    with pytest.raises(InvalidCursorError):
        world.service.list_category_messages(
            PRINCIPAL, category.id, cursor="lixo", limit=30, access_token=None, correlation_id=None
        )
