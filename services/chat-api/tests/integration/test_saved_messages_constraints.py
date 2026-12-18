"""Restricoes das tabelas da SPEC-034 (T004; modelo de dados da SPEC-034).

Rodam so com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid

import pytest
from chat_database import requires_postgres
from chat_realtime import create_group, unit_of_work
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

pytestmark = requires_postgres

PIN = text(
    "INSERT INTO pinned_messages (message_id, conversation_id, pinned_by_user_id, duration,"
    " pinned_at, expires_at) VALUES (:mid, :cid, 'user-1', :duration, now(), :expires_at)"
)
CATEGORY = text(
    "INSERT INTO message_categories (id, owner_user_id, name, name_key, created_at,"
    " updated_at) VALUES (:id, :owner, :name, :key, now(), now())"
)


def _message(engine: Engine) -> tuple[str, str]:
    conversation_id = create_group(engine, "user-1", "user-2")
    with unit_of_work(engine)() as repos:
        message, _ = repos.messages.append(conversation_id, "user-1", str(uuid.uuid4()), "oi")
    return conversation_id, message.id


def _fails(engine: Engine, statement, params: dict) -> None:
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(statement, params)


@pytest.mark.parametrize(
    ("duration", "expires_in"),
    [
        ("always", "1 day"),  # sempre, mas com prazo
        ("oneDay", None),  # 24 horas sem prazo
        ("sevenDays", None),
        ("forever", None),  # fora da lista
    ],
)
def test_check_da_duracao_e_do_prazo(clean_engine: Engine, duration, expires_in) -> None:
    conversation_id, message_id = _message(clean_engine)
    expires_at = None
    if expires_in is not None:
        with clean_engine.connect() as connection:
            expires_at = connection.execute(
                text("SELECT now() + CAST(:i AS interval)"), {"i": expires_in}
            ).scalar_one()
    _fails(
        clean_engine,
        PIN,
        {"mid": message_id, "cid": conversation_id, "duration": duration, "expires_at": expires_at},
    )


def test_fixacao_valida_e_cascade_ao_apagar_a_mensagem(clean_engine: Engine) -> None:
    conversation_id, message_id = _message(clean_engine)
    category_id = str(uuid.uuid4())
    with clean_engine.begin() as connection:
        connection.execute(
            PIN,
            {"mid": message_id, "cid": conversation_id, "duration": "always", "expires_at": None},
        )
        connection.execute(
            text(
                "INSERT INTO favorite_messages (user_id, message_id, conversation_id, created_at)"
                " VALUES ('user-2', :mid, :cid, now())"
            ),
            {"mid": message_id, "cid": conversation_id},
        )
        connection.execute(
            CATEGORY, {"id": category_id, "owner": "user-2", "name": "VIP", "key": "vip"}
        )
        connection.execute(
            text(
                "INSERT INTO message_category_marks (category_id, message_id, owner_user_id,"
                " conversation_id, created_at) VALUES (:cat, :mid, 'user-2', :cid, now())"
            ),
            {"cat": category_id, "mid": message_id, "cid": conversation_id},
        )

    # O expurgo (ADR-059) apaga a mensagem: as tres marcacoes saem; a categoria fica.
    with clean_engine.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": message_id})
        counts = connection.execute(
            text(
                "SELECT (SELECT count(*) FROM pinned_messages),"
                " (SELECT count(*) FROM favorite_messages),"
                " (SELECT count(*) FROM message_category_marks),"
                " (SELECT count(*) FROM message_categories)"
            )
        ).one()
    assert tuple(counts) == (0, 0, 0, 1)


def test_excluir_a_categoria_tira_as_marcacoes(clean_engine: Engine) -> None:
    conversation_id, message_id = _message(clean_engine)
    category_id = str(uuid.uuid4())
    with clean_engine.begin() as connection:
        connection.execute(
            CATEGORY, {"id": category_id, "owner": "user-2", "name": "VIP", "key": "vip"}
        )
        connection.execute(
            text(
                "INSERT INTO message_category_marks (category_id, message_id, owner_user_id,"
                " conversation_id, created_at) VALUES (:cat, :mid, 'user-2', :cid, now())"
            ),
            {"cat": category_id, "mid": message_id, "cid": conversation_id},
        )
        connection.execute(
            text("DELETE FROM message_categories WHERE id = :id"), {"id": category_id}
        )
        remaining = connection.execute(
            text("SELECT count(*) FROM message_category_marks")
        ).scalar_one()
    assert remaining == 0


def test_nome_repetido_por_pessoa_e_tamanho_do_nome(clean_engine: Engine) -> None:
    with clean_engine.begin() as connection:
        connection.execute(
            CATEGORY, {"id": str(uuid.uuid4()), "owner": "user-1", "name": "VIP", "key": "vip"}
        )
        # Outra pessoa pode usar o mesmo nome.
        connection.execute(
            CATEGORY, {"id": str(uuid.uuid4()), "owner": "user-2", "name": "VIP", "key": "vip"}
        )

    _fails(
        clean_engine,
        CATEGORY,
        {"id": str(uuid.uuid4()), "owner": "user-1", "name": "vip", "key": "vip"},
    )
    for name in ("", "a" * 41):
        _fails(
            clean_engine,
            CATEGORY,
            {"id": str(uuid.uuid4()), "owner": "user-1", "name": name, "key": name or "x"},
        )
