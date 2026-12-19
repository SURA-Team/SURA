"""Conversa 1 pra 1 sem o colega vigente (SPEC-024, pesquisa R11).

`sendMessage` trata a 1 pra 1 sem o periodo vigente do colega como so leitura e recusa
com 409. O detalhe, a lista e os participantes precisam dizer o mesmo: `readOnly`
verdadeiro e `canPublish` falso, para o aplicativo nao oferecer um envio que o servidor
recusa. Defeito achado na revisao de codigo da SPEC-034 (correcao 19a5448d, na #171).
`pinMessage` (SPEC-034) segue a mesma regra: sem o colega vigente, `canPinMessages` falso,
para o aplicativo nao oferecer uma fixacao que o servidor recusa com 409.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from chat_api.application.conversation_queries import (
    ConversationDetailsQueries,
    ConversationQueries,
)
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
PRINCIPAL = Principal(user_id=ME, permissions=())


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


def _participation(user_id: str) -> Participation:
    return Participation(
        user_id=user_id, role=ParticipantRole.MEMBER, can_publish=True, joined_at=NOW
    )


def _deps(current: list[Participation]) -> tuple[Any, Any]:
    conversation = _direct()
    mine = next(p for p in current if p.user_id == ME)
    repos: Any = SimpleNamespace(
        conversations=SimpleNamespace(
            get=lambda cid: conversation,
            get_current_participation=lambda cid, uid: mine if uid == ME else None,
            # SPEC-026: os periodos de quem consulta.
            list_user_participations=lambda cid, uid: [mine] if uid == ME else [],
            list_current_participations=lambda cid: list(current),
            count_current=lambda cid: len(current),
            get_current_owner=lambda cid: None,
        ),
        messages=SimpleNamespace(facts_for=lambda user_id, rows: {}),
        pinned_messages=SimpleNamespace(list_current=lambda cid: []),
        # SPEC-028: sem silencio.
        mutes=SimpleNamespace(current_for=lambda uid, cids: {}, unread_counts=lambda uid, cids: {}),
    )

    @contextmanager
    def unit_of_work() -> Iterator[Any]:
        yield repos

    profiles: Any = SimpleNamespace(
        resolve=lambda ids, **_: {
            uid: ChatProfile(id=uid, name=uid, status="active") for uid in ids
        },
        properties=lambda ids, correlation_id: {},
        # SPEC-023: sem perfil restrito.
        chat_permissions=lambda ids, correlation_id: {},
    )
    return unit_of_work, profiles


def _get(current: list[Participation]):  # type: ignore[no-untyped-def]
    unit_of_work, profiles = _deps(current)
    queries = ConversationQueries(unit_of_work, profiles, member_sync=SimpleNamespace())  # type: ignore[arg-type]
    return queries.get_conversation(PRINCIPAL, "c-1", access_token=None, correlation_id=None)


def _participants(current: list[Participation]):  # type: ignore[no-untyped-def]
    unit_of_work, profiles = _deps(current)
    queries = ConversationDetailsQueries(unit_of_work, profiles)
    return queries.list_participants(
        PRINCIPAL, "c-1", page=1, page_size=20, access_token=None, correlation_id=None
    )


def test_sem_o_colega_vigente_fica_so_leitura_e_nao_publica() -> None:
    view = _get([_participation(ME)])

    assert view.read_only is True
    assert view.viewer.can_publish is False
    assert view.viewer.can_pin_messages is False


def test_com_o_colega_ativo_publica() -> None:
    view = _get([_participation(ME), _participation("u-2")])

    assert view.read_only is False
    assert view.viewer.can_publish is True
    assert view.viewer.can_pin_messages is True


def test_participantes_sem_o_colega_vigente_nao_publicam() -> None:
    page = _participants([_participation(ME)])

    assert [(item.profile.id, item.can_publish) for item in page.items] == [(ME, False)]


def test_participantes_com_o_colega_ativo_publicam() -> None:
    page = _participants([_participation(ME), _participation("u-2")])

    assert all(item.can_publish for item in page.items)
