"""Menções contra o Contrato OpenAPI de Chat (SPEC-030, T030; pesquisa R3).

Confere `SendMessageInput.mentions` e `EditMessageInput.mentions` como o contrato os
descreve, `Message.mentions` na resposta e nos eventos, e as recusas: 400 `VALIDATION_ERROR`
(formato e `mention_not_participant`) e 403 `MENTION_NOT_ALLOWED`. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_edit import delete
from chat_mentions import (
    edit_with_mentions,
    everyone_mention,
    send_with_mentions,
    user_mention,
)
from chat_reactions import message_in_list
from chat_realtime import create_group
from chat_receipts import open_conversation
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

from chat_api.api.schemas.messages import message_created_event
from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.conversation import ConversationType
from chat_api.infrastructure.database.session import create_session_factory
from chat_api.infrastructure.postgres_message_repository import (
    PostgresMessageRepository,
)

pytestmark = requires_postgres

BODY = "@Ana e @todos, confere o 304?"
MENTION_FIELDS = {"mentions", "type", "userId", "offset", "length", "extra"}


def _group(chat_app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("dono", "u-ana"):
        chat_app.users.put(user_id)
    return create_group(engine, "dono", "u-ana")


def _mentions() -> list[dict[str, Any]]:
    return [user_mention(BODY, "Ana", "u-ana"), everyone_mention(BODY)]


def test_envio_com_mencoes_segue_o_contrato(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine)
    assert_openapi_schema(
        {
            "clientMessageId": "3f1c2b7e-8a4d-4c55-9a51-7d2f0e6b1a90",
            "body": BODY,
            "mentions": _mentions(),
        },
        "SendMessageInput",
    )

    response = send_with_mentions(chat_app, group_id, "dono", BODY, _mentions())

    assert response.status_code == 201, response.text
    assert_openapi_schema(response.json()["data"], "Message")
    assert response.json()["data"]["mentions"] == _mentions()


def test_edicao_com_mencoes_segue_o_contrato(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine)
    sent = send_with_mentions(chat_app, group_id, "dono", "rascunho", None).json()["data"]
    assert_openapi_schema({"body": BODY, "mentions": _mentions()}, "EditMessageInput")

    response = edit_with_mentions(chat_app, group_id, sent["id"], "dono", BODY, _mentions())

    assert response.status_code == 200, response.text
    assert_openapi_schema(response.json()["data"], "Message")
    assert response.json()["data"]["mentions"] == _mentions()


def test_mensagem_excluida_nao_devolve_mencoes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    sent = send_with_mentions(chat_app, group_id, "dono", BODY, _mentions()).json()["data"]
    assert delete(chat_app, group_id, sent["id"], "dono").status_code in (200, 204)

    item = message_in_list(chat_app, group_id, sent["id"], "u-ana")

    assert_openapi_schema(item, "Message")
    assert "mentions" not in item


def test_evento_message_created_leva_as_mencoes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    sent = send_with_mentions(chat_app, group_id, "dono", BODY, _mentions()).json()["data"]
    with create_session_factory(clean_engine)() as session:
        message = PostgresMessageRepository(session).get(sent["id"])
    assert message is not None
    author = ChatProfile(id="dono", name="Dono", status="active")

    event = message_created_event(message, author, False)

    assert event["data"]["message"]["mentions"] == _mentions()


@pytest.mark.parametrize(
    "mention",
    [
        {"type": "user", "userId": "u-ana", "offset": 1, "length": 4},  # nao comeca com @
        {"type": "user", "offset": 0, "length": 4},  # sem userId
        {"type": "everyone", "userId": "u-ana", "offset": 7, "length": 6},  # com userId
        {"type": "user", "userId": "u-ana", "offset": 0, "length": 1},  # menor que 2
        {"type": "outro", "offset": 0, "length": 4},
        {"type": "user", "userId": "u-ana", "offset": 0, "length": 4, "extra": True},
    ],
)
def test_item_fora_do_formato_e_400_em_mentions(
    chat_app: ChatTestApp, clean_engine: Engine, mention: dict[str, Any]
) -> None:
    group_id = _group(chat_app, clean_engine)

    response = send_with_mentions(chat_app, group_id, "dono", BODY, [mention])

    assert response.status_code == 400, response.text
    payload = response.json()
    assert_openapi_schema(payload, "Error")
    assert payload["error"]["code"] == "VALIDATION_ERROR"
    # O esquema aponta o campo do item (regra de `_first_field`, ADR-011); a regra do
    # dominio aponta a lista.
    assert payload["error"]["details"]["field"] in MENTION_FIELDS


def test_mais_de_50_mencoes_e_400(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine)
    body = "@Ana " * 51
    mentions = [
        {"type": "user", "userId": "u-ana", "offset": index * 5, "length": 4}
        for index in range(51)
    ]

    response = send_with_mentions(chat_app, group_id, "dono", body, mentions)

    assert response.status_code == 400, response.text
    assert response.json()["error"]["details"]["field"] == "mentions"


def test_mencao_de_quem_nao_participa_e_400_com_motivo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    body = "@Carla confere?"

    response = send_with_mentions(
        chat_app, group_id, "dono", body, [user_mention(body, "Carla", "u-fora")]
    )

    assert response.status_code == 400, response.text
    payload = response.json()
    assert_openapi_schema(payload, "Error")
    assert payload["error"]["details"] == {
        "field": "mentions",
        "reason": "mention_not_participant",
    }


def test_todos_na_1_pra_1_e_403_mention_not_allowed(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2"):
        chat_app.users.put(user_id)
    direct_id = open_conversation(clean_engine, ConversationType.DIRECT, "u-1", "u-2")
    body = "@todos oi"

    response = send_with_mentions(chat_app, direct_id, "u-1", body, [everyone_mention(body)])

    assert response.status_code == 403, response.text
    payload = response.json()
    assert_openapi_schema(payload, "Error")
    assert payload["error"]["code"] == "MENTION_NOT_ALLOWED"
    assert payload["error"]["details"] == {"reason": "everyone_not_allowed"}
