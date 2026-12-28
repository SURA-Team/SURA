"""Mencoes de ponta a ponta no banco (SPEC-030, T031; cenarios 2.2, 2.3 e 2.5; pesquisa R3;
plano, N3 e N4). Rodam com `CHAT_TEST_POSTGRES_URL`.

O push e o silencio da conversa sao da SPEC-028: aqui se testa a entrada que ela consome,
`SendResult.mentioned_user_ids` e `mentions_everyone`, e, de ponta a ponta (T041, SC-002),
o aviso de mencao que fura o silencio (DEC-006 q3).
"""

from __future__ import annotations

import uuid

import pytest
from chat_app import ChatTestApp, FakeFiles, FakeStructure, FakeUsers
from chat_database import requires_postgres
from chat_mentions import (
    everyone_mention,
    message_count,
    send_with_mentions,
    stored_mentions,
    user_mention,
)
from chat_notifications import mute
from chat_pins import assert_error
from chat_reactions import message_in_list
from chat_realtime import create_group, unit_of_work
from chat_receipts import open_conversation
from sqlalchemy import Engine

from chat_api.application.message_service import MessageService
from chat_api.application.profile_resolver import FreshUserLookup, ProfileResolver
from chat_api.domain.conversation import ConversationType
from chat_api.domain.mention import EveryoneNotAllowedError, MentionInput, MentionType
from chat_api.domain.permissions import Principal

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine, *members: str) -> str:
    for user_id in ("dono", *members):
        chat_app.users.put(user_id)
    return create_group(engine, "dono", *members)


def test_cenario_2_2_mencao_gravada_e_devolvida_a_todos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana", "u-bruno")
    body = "@Ana confere o 304?"
    mention = user_mention(body, "Ana", "u-ana")

    response = send_with_mentions(chat_app, group_id, "dono", body, [mention])

    assert response.status_code == 201, response.text
    sent = response.json()["data"]
    assert sent["mentions"] == [mention]
    assert stored_mentions(clean_engine, sent["id"]) == [mention]
    # Quem recebe ve o mesmo trecho, para destacar (CHAT 30.08).
    assert message_in_list(chat_app, group_id, sent["id"], "u-bruno")["mentions"] == [mention]


def test_cenario_2_3_todos_em_grupo_de_qualquer_participante(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana")
    body = "@todos reuniao as 15h"

    response = send_with_mentions(chat_app, group_id, "u-ana", body, [everyone_mention(body)])

    assert response.status_code == 201, response.text
    assert response.json()["data"]["mentions"] == [everyone_mention(body)]


def test_cenario_2_5_quem_nao_participa_e_recusado_e_nada_e_gravado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana")
    chat_app.users.put("u-fora")
    body = "@Carla pode vir?"

    response = send_with_mentions(
        chat_app, group_id, "dono", body, [user_mention(body, "Carla", "u-fora")]
    )

    error = assert_error(response, 400, "VALIDATION_ERROR")
    assert error["details"] == {"field": "mentions", "reason": "mention_not_participant"}
    assert message_count(clean_engine, group_id) == 0


def test_cenario_2_5_texto_com_arroba_sem_item_e_texto_comum(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana")

    response = send_with_mentions(chat_app, group_id, "dono", "@Carla pode vir?", None)

    assert response.status_code == 201, response.text
    sent = response.json()["data"]
    assert "mentions" not in sent
    assert stored_mentions(clean_engine, sent["id"]) is None


def test_todos_na_conversa_1_pra_1_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    direct_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    body = "@todos oi"

    response = send_with_mentions(chat_app, direct_id, "u-1", body, [everyone_mention(body)])

    error = assert_error(response, 403, "MENTION_NOT_ALLOWED")
    assert error["details"] == {"reason": "everyone_not_allowed"}
    assert message_count(clean_engine, direct_id) == 0


# --- Entrada do push da SPEC-028 (SC-002, de ponta a ponta no T041) --------------------


@pytest.fixture
def messages(clean_engine: Engine) -> MessageService:
    users = FakeUsers()
    for user_id in ("dono", "u-ana", "u-bruno"):
        users.put(user_id)
    profiles = ProfileResolver(users=users, structure=FakeStructure(), files=FakeFiles())
    return MessageService(unit_of_work(clean_engine), FreshUserLookup(users, profiles), profiles)


def _send(
    service: MessageService, conversation_id: str, body: str, *mentions: MentionInput
) -> object:
    return service.send_message(
        Principal(user_id="dono", permissions=()),
        conversation_id,
        str(uuid.uuid4()),
        body,
        access_token=None,
        correlation_id="corr",
        mentions=mentions,
    )


def test_resultado_do_envio_leva_quem_foi_mencionado(
    messages: MessageService, clean_engine: Engine
) -> None:
    group_id = create_group(clean_engine, "dono", "u-ana", "u-bruno")
    body = "@Ana e @Ana, e @todos"

    result = _send(
        messages,
        group_id,
        body,
        MentionInput(MentionType.USER, 0, 4, "u-ana"),
        MentionInput(MentionType.USER, 7, 4, "u-ana"),
        MentionInput(MentionType.EVERYONE, 15, 6),
    )

    assert result.mentioned_user_ids == ("u-ana",)  # type: ignore[attr-defined]
    assert result.mentions_everyone is True  # type: ignore[attr-defined]


def test_resultado_sem_mencao_nao_leva_ninguem(
    messages: MessageService, clean_engine: Engine
) -> None:
    group_id = create_group(clean_engine, "dono", "u-ana")

    result = _send(messages, group_id, "@Ana sem item")

    assert result.mentioned_user_ids == ()  # type: ignore[attr-defined]
    assert result.mentions_everyone is False  # type: ignore[attr-defined]


def test_todos_recusado_no_servico_sem_gravar(
    messages: MessageService, clean_engine: Engine
) -> None:
    direct_id = open_conversation(clean_engine, ConversationType.DIRECT, "dono", "u-ana")

    with pytest.raises(EveryoneNotAllowedError):
        _send(messages, direct_id, "@todos", MentionInput(MentionType.EVERYONE, 0, 6))
    assert message_count(clean_engine, direct_id) == 0


# --- De ponta a ponta com o push da SPEC-028 (T041, SC-002) -----------------------------


def _published_types(chat_app: ChatTestApp) -> dict[str, list[str]]:
    """Tipo do aviso de cada destinatario, na ultima mensagem."""

    by_user: dict[str, list[str]] = {}
    for event in chat_app.notifications.published:
        for recipient in event.recipients:
            by_user.setdefault(recipient.user_id, []).append(str(event.type))
    return by_user


def test_sc_002_mencao_fura_o_silencio(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana", "u-bruno")
    for user_id in ("u-ana", "u-bruno"):
        assert mute(chat_app, group_id, user_id, "always").status_code == 200
    body = "@Ana confere o 304?"

    response = send_with_mentions(
        chat_app, group_id, "dono", body, [user_mention(body, "Ana", "u-ana")]
    )

    assert response.status_code == 201, response.text
    # So a mencionada recebe, mesmo silenciada; o outro silenciado, nada.
    assert _published_types(chat_app) == {"u-ana": ["chat.mention"]}


def test_sc_002_todos_fura_o_silencio(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine, "u-ana", "u-bruno")
    assert mute(chat_app, group_id, "u-bruno", "always").status_code == 200
    body = "@todos reuniao as 15h"

    response = send_with_mentions(chat_app, group_id, "dono", body, [everyone_mention(body)])

    assert response.status_code == 201, response.text
    assert _published_types(chat_app) == {
        "u-ana": ["chat.everyoneMention"],
        "u-bruno": ["chat.everyoneMention"],
    }
