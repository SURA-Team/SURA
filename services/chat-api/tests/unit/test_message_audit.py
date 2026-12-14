"""Auditoria da edicao (SPEC-031, T030; cenario 1.5, FR-005, SC-002; ADR-059, item 7).

`ChatMessageEdited` leva quem editou, a mensagem, `conversationId` e a hora, na categoria
"Alteracoes de cadastro", e nunca o texto antigo nem o novo. O caso de uso roda com
dubles dos repositorios, sem banco: a auditoria sai depois da transacao, e a repeticao
com o mesmo texto e a recusa nao geram evento (R7).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest

from chat_api.application.errors import MessageWindowExpiredError
from chat_api.application.message_change_service import (
    MESSAGE_RESOURCE,
    MessageChangeService,
)
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.audit import AuditAction, AuditCategory
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ConversationType,
)
from chat_api.domain.message import Message
from chat_api.domain.participation import open_period
from chat_api.domain.permissions import Principal
from chat_api.infrastructure.audit import InMemoryAuditTrail

AUTHOR = "u-1"
CONVERSATION = "c-1"
MESSAGE = "m-1"
OLD_BODY = "Texto antigo e sigiloso"
NEW_BODY = "Texto novo e sigiloso"
SENT_AT = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


class _Store:
    """Dubles dos repositorios de uma transacao, com o estado compartilhado."""

    def __init__(self, now: datetime) -> None:
        self.now = now
        self.message = Message(
            id=MESSAGE,
            conversation_id=CONVERSATION,
            seq=1,
            author_user_id=AUTHOR,
            client_message_id="cm-1",
            body=OLD_BODY,
            created_at=SENT_AT,
        )
        self.conversation = Conversation(
            id=CONVERSATION,
            shape=ConversationShape(type=ConversationType.GROUP, name="Turno"),
            created_by=AUTHOR,
            created_at=SENT_AT,
            last_activity_at=SENT_AT,
        )
        self.participation = open_period(AUTHOR, SENT_AT - timedelta(days=1))
        self.versions: list[dict[str, Any]] = []
        self.notices: list[tuple[str, str]] = []
        self.committed = 0
        self.audit = InMemoryAuditTrail()

    @contextmanager
    def unit_of_work(self) -> Iterator[Any]:
        yield SimpleNamespace(
            conversations=SimpleNamespace(
                get=lambda _id: self.conversation,
                get_current_participation=lambda _c, _u: self.participation,
                list_current_participations=lambda _c: [self.participation],
            ),
            members=SimpleNamespace(get=lambda _u: None),
            messages=SimpleNamespace(
                database_now=lambda: self.now,
                lock_for_change=lambda _c, _m, since: self.message,
                save_edit=self._save_edit,
            ),
            message_versions=SimpleNamespace(append=self._append_version),
            notifier=SimpleNamespace(
                notify_message_updated=lambda c, m, _corr: self.notices.append((c, m))
            ),
        )
        # Saiu sem erro: o commit. A auditoria precisa vir depois dele.
        self.committed += 1

    def _save_edit(self, _id: str, body: str, edited_at: datetime) -> None:
        self.message = replace(self.message, body=body, edited_at=edited_at)

    def _append_version(self, message_id: str, body: str, **fields: Any) -> None:
        self.versions.append({"message_id": message_id, "body": body, **fields})


class _Profiles:
    def resolve(self, ids: list[str], **_: Any) -> dict[str, ChatProfile]:
        return {i: ChatProfile(id=i, name="Ana", status="active") for i in ids}

    def properties(self, ids: list[str], _correlation_id: Any) -> dict[str, Any]:
        return {}


def _service(store: _Store) -> MessageChangeService:
    audit = store.audit
    original_record = audit.record

    def record(event: Any) -> None:
        # A auditoria e emitida so depois do commit da edicao.
        assert store.committed >= 2, "auditoria antes do commit"
        original_record(event)

    audit.record = record  # type: ignore[method-assign]
    return MessageChangeService(
        store.unit_of_work, SimpleNamespace(lookup=lambda *_: []), _Profiles(), audit
    )


def _edit(store: _Store, body: str = NEW_BODY) -> Any:
    return _service(store).edit_message(
        Principal(user_id=AUTHOR, permissions=()),
        CONVERSATION,
        MESSAGE,
        body,
        access_token="token",
        correlation_id="corr-1",
    )


def test_edicao_audita_so_o_fato_sem_o_texto() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))

    view = _edit(store)

    assert view.message.body == NEW_BODY
    [event] = store.audit.list_events()
    assert event.action is AuditAction.CHAT_MESSAGE_EDITED
    assert event.action.value == "ChatMessageEdited"
    assert event.category is AuditCategory.REGISTRATION_CHANGES
    assert (event.user_id, event.resource_type, event.resource_id) == (
        AUTHOR,
        MESSAGE_RESOURCE,
        MESSAGE,
    )
    assert event.metadata == {"conversationId": CONVERSATION}
    assert event.correlation_id == "corr-1"
    assert isinstance(event.created_at, datetime)
    # Nenhum campo do evento leva o texto, nem o antigo nem o novo.
    dumped = repr(asdict(event))
    for secret in (OLD_BODY, NEW_BODY, "sigiloso"):
        assert secret not in dumped
    # A versao guarda o texto substituido, e o aviso sai na transacao.
    assert [v["body"] for v in store.versions] == [OLD_BODY]
    assert store.notices == [(CONVERSATION, MESSAGE)]


def test_repeticao_com_o_mesmo_texto_nao_audita_nem_grava_versao() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=3))

    view = _edit(store, OLD_BODY)

    assert view.message.edited_at is None
    assert store.audit.list_events() == []
    assert store.versions == []
    assert store.notices == []


def test_edicao_recusada_nao_audita() -> None:
    store = _Store(now=SENT_AT + timedelta(minutes=16))

    with pytest.raises(MessageWindowExpiredError):
        _edit(store)

    assert store.audit.list_events() == []
    assert store.versions == []
    assert store.message.body == OLD_BODY
