"""`readable_message`: a mensagem que a pessoa pode ler (SPEC-034, T009 e T052; pesquisa R8).

Com a leitura por periodos da SPEC-026, quem saiu le o historico daquele periodo, mas
favoritar e categorizar continuam exigindo a participacao vigente: 404
`CONVERSATION_NOT_FOUND` (FR-005, D-034-3); a favorita feita antes da saida continua em
`listFavoriteMessages` (cenario 2.5).

Rodam so com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_history import list_messages
from chat_pins import assert_error, send
from chat_realtime import add_member, create_group, db_now, unit_of_work
from chat_saved import favorite, favorites_data, new_category, set_categories
from sqlalchemy import Engine

from chat_api.domain.participation import LeftReason

pytestmark = requires_postgres


def _append(engine: Engine, conversation_id: str, author: str, body: str = "oi"):
    with unit_of_work(engine)() as repos:
        message, _ = repos.messages.append(conversation_id, author, str(uuid.uuid4()), body)
    return message


def _readable(engine: Engine, conversation_id: str, message_id: str, user_id: str):
    with unit_of_work(engine)() as repos:
        return repos.message_reader.readable_message(conversation_id, message_id, user_id)


def test_mensagem_visivel_no_periodo_vigente(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    message = _append(clean_engine, conversation_id, "user-1", "check-in às 15h")

    assert _readable(clean_engine, conversation_id, message.id, "user-2") == message
    assert _readable(clean_engine, conversation_id, message.id, "user-1") == message


def test_mensagem_inexistente_ou_identificador_invalido(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")

    assert _readable(clean_engine, conversation_id, str(uuid.uuid4()), "user-1") is None
    assert _readable(clean_engine, conversation_id, "msg-1", "user-1") is None
    assert _readable(clean_engine, "conv-1", str(uuid.uuid4()), "user-1") is None


def test_mensagem_de_outra_conversa(clean_engine: Engine) -> None:
    first = create_group(clean_engine, "user-1", "user-2")
    second = create_group(clean_engine, "user-1", "user-2")
    message = _append(clean_engine, second, "user-1")

    assert _readable(clean_engine, first, message.id, "user-1") is None


def test_mensagem_anterior_a_entrada(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    before = _append(clean_engine, conversation_id, "user-1", "antes")
    add_member(clean_engine, conversation_id, "user-3")
    after = _append(clean_engine, conversation_id, "user-1", "depois")

    assert _readable(clean_engine, conversation_id, before.id, "user-3") is None
    assert _readable(clean_engine, conversation_id, after.id, "user-3") == after


def test_quem_nao_participa_ou_saiu_nao_le(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    message = _append(clean_engine, conversation_id, "user-1")

    assert _readable(clean_engine, conversation_id, message.id, "user-9") is None

    with unit_of_work(clean_engine)() as repos:
        repos.conversations.close_participation(
            conversation_id, "user-2", db_now(clean_engine), LeftReason.LEFT
        )
    # Mesmo com a leitura por periodos da SPEC-026, so o periodo vigente vale (R8, D-034-3).
    assert _readable(clean_engine, conversation_id, message.id, "user-2") is None


def test_quem_saiu_le_o_historico_mas_nao_favorita_nem_categoriza(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2", name="Recepção")
    kept = send(chat_app, group_id, "dono", body="Telefone do fornecedor")["id"]
    other = send(chat_app, group_id, "dono", body="Escala de sábado")["id"]
    category_id = new_category(chat_app, "u-2", "Fornecedores")
    assert favorite(chat_app, group_id, kept, "u-2").status_code == 204

    with unit_of_work(clean_engine)() as repos:
        repos.conversations.close_participation(
            group_id, "u-2", db_now(clean_engine), LeftReason.LEFT
        )

    # A SPEC-026 abre o periodo encerrado para leitura...
    history = list_messages(chat_app, group_id, "u-2")
    assert history.status_code == 200, history.text
    assert {item["id"] for item in history.json()["data"]["items"]} == {kept, other}
    # ...mas favoritar e categorizar pedem a participacao vigente (FR-005, D-034-3).
    assert _readable(clean_engine, group_id, other, "u-2") is None
    for message_id in (kept, other):
        assert_error(favorite(chat_app, group_id, message_id, "u-2"), 404, "CONVERSATION_NOT_FOUND")
        assert_error(
            set_categories(chat_app, group_id, message_id, "u-2", [category_id]),
            404,
            "CONVERSATION_NOT_FOUND",
        )

    # Cenario 2.5: a favorita feita antes da saida continua na lista.
    data = favorites_data(chat_app, "u-2")
    assert [item["message"]["id"] for item in data["items"]] == [kept]
    assert data["totalCount"] == 1
