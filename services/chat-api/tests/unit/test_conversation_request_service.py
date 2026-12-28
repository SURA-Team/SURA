"""Caso de uso de aceitar, arquivar e excluir (SPEC-023, T030), com repositorio em memoria."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any

import pytest

from chat_api.application.conversation_request_service import ConversationRequestService
from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    PermissionDeniedError,
)
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ConversationType,
    ParticipantRole,
)
from chat_api.domain.conversation_request import RequestState, RequestStatus
from chat_api.domain.participation import Participation
from chat_api.domain.permissions import GrantedPermission, Principal

AT = datetime(2026, 12, 13, tzinfo=UTC)
DIRECT = Conversation(
    id="c-1",
    shape=ConversationShape(ConversationType.DIRECT, direct_key="u-1:u-2"),
    created_by="u-1",
    created_at=AT,
    last_activity_at=AT,
)
GROUP = Conversation(
    id="g-1",
    shape=ConversationShape(ConversationType.GROUP, name="Grupo"),
    created_by="u-1",
    created_at=AT,
    last_activity_at=AT,
)


@dataclass
class FakeConversations:
    conversations: dict[str, Conversation]
    participations: dict[tuple[str, str], Participation]
    locked: list[tuple[str, str]] = field(default_factory=list)
    saved: list[tuple[str, str, RequestState]] = field(default_factory=list)
    authorized: list[tuple[str, str]] = field(default_factory=list)

    def authorize_continuation(self, conversation_id: str, user_id: str, at: datetime) -> bool:
        current = self.participations[(conversation_id, user_id)]
        if current.continuation_authorized_at is not None:
            return False
        self.authorized.append((conversation_id, user_id))
        self.participations[(conversation_id, user_id)] = replace(
            current, continuation_authorized_at=at
        )
        return True

    def get(self, conversation_id: str) -> Conversation | None:
        return self.conversations.get(conversation_id)

    def lock_current_participation(self, conversation_id: str, user_id: str) -> Any:
        self.locked.append((conversation_id, user_id))
        return self.participations.get((conversation_id, user_id))

    def save_request_state(
        self, conversation_id: str, user_id: str, state: RequestState, at: datetime
    ) -> bool:
        self.saved.append((conversation_id, user_id, state))
        current = self.participations[(conversation_id, user_id)]
        self.participations[(conversation_id, user_id)] = replace(
            current, request_status=state.status, request_first_seq=state.first_seq
        )
        return True


@dataclass
class FakeLog:
    events: list[tuple[str, str, str]] = field(default_factory=list)

    def event(
        self, event_type: str, *, correlation_id: str | None, conversation_id: str, user_id: str
    ) -> None:
        self.events.append((event_type, conversation_id, user_id))


def _participation(user_id: str, status: RequestStatus | None) -> Participation:
    return Participation(
        user_id=user_id,
        role=ParticipantRole.MEMBER,
        can_publish=False,
        joined_at=AT,
        request_status=status,
        request_first_seq=1 if status else None,
    )


def _service(status: RequestStatus | None, conversation: Conversation = DIRECT):
    conversations = FakeConversations(
        conversations={conversation.id: conversation},
        participations={(conversation.id, "u-2"): _participation("u-2", status)},
    )
    repos = type("Repos", (), {"conversations": conversations})()

    @contextmanager
    def unit_of_work():  # type: ignore[no-untyped-def]
        yield repos

    log = FakeLog()
    return ConversationRequestService(unit_of_work, log, clock=lambda: AT), conversations, log


U2 = Principal(user_id="u-2", permissions=())


@pytest.mark.parametrize(
    ("action", "start", "end", "event"),
    [
        ("accept", RequestStatus.PENDING, RequestStatus.ACCEPTED, "chat_request_accepted"),
        ("archive", RequestStatus.PENDING, RequestStatus.ARCHIVED, "chat_request_archived"),
        ("delete", RequestStatus.ARCHIVED, RequestStatus.DELETED, "chat_request_deleted"),
    ],
)
def test_acao_grava_com_trava_e_registra_o_log(
    action: str, start: RequestStatus, end: RequestStatus, event: str
) -> None:
    service, conversations, log = _service(start)

    getattr(service, action)(U2, "c-1", correlation_id="corr")

    assert conversations.locked == [("c-1", "u-2")]
    assert conversations.saved == [("c-1", "u-2", RequestState(end, 1))]
    assert log.events == [(event, "c-1", "u-2")]


def test_repetir_nao_grava_nem_registra() -> None:
    service, conversations, log = _service(RequestStatus.ARCHIVED)

    service.archive(U2, "c-1", correlation_id=None)

    assert conversations.saved == []
    assert log.events == []


@pytest.mark.parametrize("action", ["archive", "delete"])
def test_conversa_aceita_e_409(action: str) -> None:
    service, conversations, _ = _service(RequestStatus.ACCEPTED)

    with pytest.raises(ConversationActionNotAllowedError):
        getattr(service, action)(U2, "c-1", correlation_id=None)
    assert conversations.saved == []


def test_grupo_e_409() -> None:
    service, _, _ = _service(None, GROUP)

    with pytest.raises(ConversationActionNotAllowedError):
        service.accept(U2, "g-1", correlation_id=None)


def test_quem_nao_participa_e_404() -> None:
    service, _, _ = _service(RequestStatus.PENDING)

    with pytest.raises(ConversationNotFoundError):
        service.accept(Principal(user_id="u-9", permissions=()), "c-1", correlation_id=None)
    with pytest.raises(ConversationNotFoundError):
        service.accept(U2, "nao-existe", correlation_id=None)


# Autorizacao de continuacao (SPEC-023, T058; pesquisa R8).

RESTRITA = Principal(
    user_id="u-2", permissions=(GrantedPermission("chat.restrictedProfile.apply"),)
)


def test_autorizar_grava_uma_vez_e_registra_o_log() -> None:
    service, conversations, log = _service(RequestStatus.ACCEPTED)

    service.authorize_continuation(RESTRITA, "c-1", correlation_id=None)
    service.authorize_continuation(RESTRITA, "c-1", correlation_id=None)

    assert conversations.authorized == [("c-1", "u-2")]
    assert log.events == [("chat_continuation_authorized", "c-1", "u-2")]


def test_autorizar_sem_perfil_restrito_e_403() -> None:
    service, conversations, _ = _service(RequestStatus.ACCEPTED)

    with pytest.raises(PermissionDeniedError) as caught:
        service.authorize_continuation(U2, "c-1", correlation_id=None)

    assert caught.value.required_permission == "chat.restrictedProfile.apply"
    assert conversations.authorized == []


def test_autorizar_em_grupo_e_409_e_fora_dela_404() -> None:
    service, _, _ = _service(None, GROUP)

    with pytest.raises(ConversationActionNotAllowedError):
        service.authorize_continuation(RESTRITA, "g-1", correlation_id=None)
    with pytest.raises(ConversationNotFoundError):
        service.authorize_continuation(RESTRITA, "nao-existe", correlation_id=None)


def test_aceite_da_pessoa_restrita_autoriza_a_continuacao() -> None:
    service, conversations, _ = _service(RequestStatus.PENDING)

    service.accept(RESTRITA, "c-1", correlation_id=None)

    assert conversations.authorized == [("c-1", "u-2")]


def test_aceite_de_quem_nao_e_restrito_nao_autoriza() -> None:
    service, conversations, _ = _service(RequestStatus.PENDING)

    service.accept(U2, "c-1", correlation_id=None)

    assert conversations.authorized == []
