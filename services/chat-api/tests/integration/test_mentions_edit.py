"""Edicao com mencoes (SPEC-030, T033; pesquisa R3; plano, N3). Rodam com
`CHAT_TEST_POSTGRES_URL`.

`EditMessageInput.mentions` reenvia a lista do texto novo, com a regra do envio; ausente, as
mencoes saem. A edicao nao gera aviso: ela so sai por `message.updated`, como qualquer
edicao (SPEC-031), e nao entra no resultado do envio que a SPEC-028 consome.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_mentions import (
    edit_with_mentions,
    everyone_mention,
    mentions_is_sql_null,
    send_with_mentions,
    stored_mentions,
    user_mention,
)
from chat_pins import assert_error
from chat_realtime import create_group
from sqlalchemy import Engine

pytestmark = requires_postgres


def _sent(chat_app: ChatTestApp, engine: Engine) -> tuple[str, str]:
    for user_id in ("dono", "u-ana", "u-bruno"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-ana", "u-bruno")
    body = "@Ana confere o 304?"
    response = send_with_mentions(
        chat_app, group_id, "dono", body, [user_mention(body, "Ana", "u-ana")]
    )
    assert response.status_code == 201, response.text
    return group_id, response.json()["data"]["id"]


def test_edicao_troca_as_mencoes_pelas_do_texto_novo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _sent(chat_app, clean_engine)
    body = "@Bruno e @todos, confere o 304?"
    mentions = [user_mention(body, "Bruno", "u-bruno"), everyone_mention(body)]

    response = edit_with_mentions(chat_app, group_id, message_id, "dono", body, mentions)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["mentions"] == mentions
    assert stored_mentions(clean_engine, message_id) == mentions


def test_edicao_sem_mencoes_tira_as_mencoes(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, message_id = _sent(chat_app, clean_engine)

    response = edit_with_mentions(
        chat_app, group_id, message_id, "dono", "Ana, confere o 304?", None
    )

    assert response.status_code == 200, response.text
    assert "mentions" not in response.json()["data"]
    assert mentions_is_sql_null(clean_engine, message_id)


def test_envio_sem_mencoes_deixa_a_coluna_nula(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-ana"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-ana")

    response = send_with_mentions(chat_app, group_id, "dono", "sem mencao", None)

    assert response.status_code == 201, response.text
    assert mentions_is_sql_null(clean_engine, response.json()["data"]["id"])


def test_edicao_com_quem_nao_participa_e_recusada_e_nada_muda(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _sent(chat_app, clean_engine)
    chat_app.users.put("u-fora")
    body = "@Carla confere o 304?"

    response = edit_with_mentions(
        chat_app, group_id, message_id, "dono", body, [user_mention(body, "Carla", "u-fora")]
    )

    error = assert_error(response, 400, "VALIDATION_ERROR")
    assert error["details"]["reason"] == "mention_not_participant"
    assert stored_mentions(clean_engine, message_id) == [
        {"type": "user", "userId": "u-ana", "offset": 0, "length": 4}
    ]


def test_edicao_com_o_mesmo_texto_mantem_as_mencoes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    # Repeticao sem mudanca (SPEC-031, N8): nada e gravado.
    group_id, message_id = _sent(chat_app, clean_engine)

    response = edit_with_mentions(
        chat_app, group_id, message_id, "dono", "@Ana confere o 304?", None
    )

    assert response.status_code == 200, response.text
    assert "editedAt" not in response.json()["data"]
    assert len(stored_mentions(clean_engine, message_id)) == 1
