"""`@todos` em canal (SPEC-030, T032; cenario 2.4 e SC-003; DEC-008 q1; plano, N4). Rodam
com `CHAT_TEST_POSTGRES_URL`.

Chamado direto na API por quem nao publica no canal, `@todos` e recusado e nada e gravado.
Quem nao publica ja e recusado pela regra do envio (`canPublish`); a conferencia da propria
mencao (`MENTION_NOT_ALLOWED`) fica no teste unitario, para o caso de essa regra mudar.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_mentions import everyone_mention, message_count, send_with_mentions
from chat_pins import PUBLISH_GENERAL, assert_error
from chat_reactions import general_channel_with
from chat_receipts import open_conversation
from sqlalchemy import Engine

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres

BODY = "@todos reuniao geral as 15h"


def test_quem_so_le_o_canal_geral_nao_usa_todos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-leitor")
    general_id = general_channel_with(clean_engine, "u-leitor")

    response = send_with_mentions(
        chat_app, general_id, "u-leitor", BODY, [everyone_mention(BODY)]
    )

    assert_error(response, 403, "FORBIDDEN")
    assert message_count(clean_engine, general_id) == 0


def test_quem_publica_no_canal_geral_usa_todos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-gestor")
    general_id = general_channel_with(clean_engine, "u-gestor")

    response = send_with_mentions(
        chat_app, general_id, "u-gestor", BODY, [everyone_mention(BODY)], PUBLISH_GENERAL
    )

    assert response.status_code == 201, response.text
    assert response.json()["data"]["mentions"] == [everyone_mention(BODY)]


def test_quem_nao_foi_liberado_no_canal_manual_nao_usa_todos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-dono", "u-membro"):
        chat_app.users.put(user_id)
    channel_id = open_conversation(clean_engine, ConversationType.CHANNEL, "u-dono", "u-membro")

    response = send_with_mentions(
        chat_app, channel_id, "u-membro", BODY, [everyone_mention(BODY)]
    )

    # A regra do envio: quem nao foi liberado nao escreve (SPEC-022, `canPublish`).
    assert_error(response, 409, "CONVERSATION_ACTION_NOT_ALLOWED")
    assert message_count(clean_engine, channel_id) == 0


def test_dono_do_canal_manual_usa_todos(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    for user_id in ("u-dono", "u-membro"):
        chat_app.users.put(user_id)
    channel_id = open_conversation(clean_engine, ConversationType.CHANNEL, "u-dono", "u-membro")

    response = send_with_mentions(chat_app, channel_id, "u-dono", BODY, [everyone_mention(BODY)])

    assert response.status_code == 201, response.text
