"""`getConversation` na conversa 1 pra 1 sem o colega vigente (SPEC-034, revisao).

`sendMessage` e `pinMessage` tratam a 1 pra 1 sem o periodo vigente do colega como so
leitura. O detalhe precisa dizer o mesmo: `readOnly` verdadeiro e `canPinMessages`
falso, para o aplicativo nao oferecer uma fixacao que o servidor recusa com 409.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from chat_api.application.conversation_queries import ConversationQueries
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import Principal

NOW = datetime(2026, 12, 14, 9, 0, tzinfo=UTC)
ME = "u-1"


def _direct() -> Conversation:
    return Conversation(
        id="c-1",
        shape=ConversationShape(type=ConversationType.DIRECT, direct_key="u-1:u-2"),
        created_by=ME,
        created_at=NOW,
        last_activity_at=NOW,
        last_message_at=NOW,
        last_seq=0,
    )


def _queries(current: list[Participation]) -> ConversationQueries:
    conversation = _direct()
    mine = next(p for p in current if p.user_id == ME)
    repos: Any = SimpleNamespace(
        conversations=SimpleNamespace(
            get=lambda cid: conversation,
            get_current_participation=lambda cid, uid: mine if uid == ME else None,
            list_current_participations=lambda cid: list(current),
            count_current=lambda cid: len(current),
            get_current_owner=lambda cid: None,
        ),
        messages=SimpleNamespace(facts_for=lambda user_id, rows: {}),
        pinned_messages=SimpleNamespace(list_current=lambda cid: []),
    )

    @contextmanager
    def unit_of_work() -> Iterator[Any]:
        yield repos

    profiles: Any = SimpleNamespace(
        resolve=lambda ids, **_: {uid: ChatProfile(id=uid, name=uid, status="active") for uid in ids},
        properties=lambda ids, correlation_id: {},
    )
    return ConversationQueries(unit_of_work, profiles, member_sync=SimpleNamespace())  # type: ignore[arg-type]


def _participation(user_id: str) -> Participation:
    return Participation(
        user_id=user_id, role=ParticipantRole.MEMBER, can_publish=True, joined_at=NOW
    )


def _get(queries: ConversationQueries):  # type: ignore[no-untyped-def]
    return queries.get_conversation(
        Principal(user_id=ME, permissions=()), "c-1", access_token=None, correlation_id=None
    )


def test_sem_o_colega_vigente_fica_so_leitura_e_nao_fixa() -> None:
    view = _get(_queries([_participation(ME)]))

    assert view.read_only is True
    assert view.viewer.can_pin_messages is False


def test_com_o_colega_ativo_fixa() -> None:
    view = _get(_queries([_participation(ME), _participation("u-2")]))

    assert view.read_only is False
    assert view.viewer.can_pin_messages is True
