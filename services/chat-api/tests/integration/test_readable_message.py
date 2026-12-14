"""`readable_message`: a mensagem que a pessoa pode ler (SPEC-034, T009; pesquisa R8).

Rodam so com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid

from chat_database import requires_postgres
from chat_realtime import add_member, create_group, db_now, unit_of_work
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
    # Ate o merge da SPEC-026, so o periodo vigente vale (pesquisa R8, D-034-3).
    assert _readable(clean_engine, conversation_id, message.id, "user-2") is None
