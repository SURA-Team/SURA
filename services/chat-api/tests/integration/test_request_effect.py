"""Efeito do envio para o push e estado para a leitura (SPEC-023, T064 e T065; historia 5;
pesquisa R11). Rodam com `CHAT_TEST_POSTGRES_URL`.

O push e o "entregue" de ponta a ponta sao testados pela SPEC-028 e pela SPEC-025; aqui
se testa a regra que elas consomem: `SendResult.request_effect` e `request_status`.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

import pytest
from chat_app import FakeFiles, FakeStructure, FakeUsers
from chat_database import requires_postgres
from chat_realtime import unit_of_work
from sqlalchemy import Engine, text

from chat_api.application.conversation_request_service import ConversationRequestService
from chat_api.application.direct_conversation_service import DirectConversationService
from chat_api.application.message_service import MessageService
from chat_api.application.profile_resolver import FreshUserLookup, ProfileResolver
from chat_api.domain.conversation_request import RequestEffect
from chat_api.domain.permissions import Principal

pytestmark = requires_postgres

A = Principal(user_id="u-1", permissions=())
B = Principal(user_id="u-2", permissions=())


@dataclass
class Log:
    events: list[tuple[str, str, str]] = field(default_factory=list)

    def event(
        self, event_type: str, *, correlation_id: str | None, conversation_id: str, user_id: str
    ) -> None:
        self.events.append((event_type, conversation_id, user_id))


@dataclass
class Services:
    messages: MessageService
    requests: ConversationRequestService
    log: Log
    conversation_id: str


@pytest.fixture
def services(clean_engine: Engine) -> Services:
    users = FakeUsers()
    users.put("u-1", name="Ana")
    users.put("u-2", name="Bruno")
    profiles = ProfileResolver(users=users, structure=FakeStructure(), files=FakeFiles())
    fresh = FreshUserLookup(users, profiles)
    uow = unit_of_work(clean_engine)
    log = Log()
    messages = MessageService(uow, fresh, profiles, request_log=log)
    # O detalhe devolvido pela abertura nao e usado aqui.
    direct = DirectConversationService(uow, fresh, queries=_NoQueries())  # type: ignore[arg-type]
    conversation_id = direct.open(A, "u-2", access_token=None, correlation_id=None).conversation
    return Services(messages, ConversationRequestService(uow, log), log, conversation_id)


class _NoQueries:
    def get_conversation(self, principal: Principal, conversation_id: str, **kwargs: object) -> str:
        return conversation_id


def _send(services: Services, principal: Principal = A) -> RequestEffect:
    result = services.messages.send_message(
        principal,
        services.conversation_id,
        str(uuid.uuid4()),
        "Texto que nao vai ao log",
        access_token=None,
        correlation_id="corr",
    )
    return result.request_effect


def _status(engine: Engine, conversation_id: str, user_id: str) -> str:
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT request_status FROM conversation_participants"
                " WHERE conversation_id = :c AND user_id = :u AND left_at IS NULL"
            ),
            {"c": conversation_id, "u": user_id},
        ).scalar_one()


def test_cenarios_5_1_e_5_2_um_request_opened_e_depois_quieto(services: Services) -> None:
    effects = [_send(services) for _ in range(3)]

    assert effects == [
        RequestEffect.REQUEST_OPENED,
        RequestEffect.REQUEST_QUIET,
        RequestEffect.REQUEST_QUIET,
    ]
    # SC-003: um evento so, sem o texto da mensagem.
    assert services.log.events == [("chat_request_opened", services.conversation_id, "u-1")]


def test_cenario_5_3_arquivada_fica_quieta_e_fora_do_contador(
    services: Services, clean_engine: Engine
) -> None:
    _send(services)
    services.requests.archive(B, services.conversation_id, correlation_id=None)

    assert _send(services) is RequestEffect.REQUEST_QUIET
    assert _status(clean_engine, services.conversation_id, "u-2") == "archived"
    with unit_of_work(clean_engine)() as repos:
        assert repos.conversations.count_pending_requests("u-2") == 0


def test_solicitacao_reaberta_depois_de_excluida_abre_de_novo(services: Services) -> None:
    _send(services)
    services.requests.delete(B, services.conversation_id, correlation_id=None)

    assert _send(services) is RequestEffect.REQUEST_OPENED
    assert [event[0] for event in services.log.events] == [
        "chat_request_opened",
        "chat_request_deleted",
        "chat_request_opened",
    ]


def test_conversa_aceita_nao_tem_efeito(services: Services) -> None:
    _send(services)
    services.requests.accept(B, services.conversation_id, correlation_id=None)

    assert _send(services) is RequestEffect.NONE
    assert _send(services, B) is RequestEffect.NONE


def test_cenarios_5_4_e_5_5_leitura_sem_aceite_continua_pending(
    services: Services, clean_engine: Engine
) -> None:
    _send(services)

    services.messages.mark_conversation_read(B, services.conversation_id, 1)

    # A SPEC-025 le este estado para mostrar so "entregue" ate o aceite.
    assert _status(clean_engine, services.conversation_id, "u-2") == "pending"
    services.requests.accept(B, services.conversation_id, correlation_id=None)
    assert _status(clean_engine, services.conversation_id, "u-2") == "accepted"
