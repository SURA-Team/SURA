"""Versoes anteriores da mensagem editada (SPEC-031, T027; cenario 1.5, caso de borda das
varias edicoes; ADR-059, itens 1, 3 e 5; modelo de dados, `message_versions`).

- Cada edicao grava uma linha com o texto substituido, numerada a partir de 1 (o texto
  original), com `replaced_at` igual ao `edited_at` daquela edicao e quem editou.
- A repeticao com o mesmo texto nao grava versao.
- O expurgo da mensagem leva as versoes (`ON DELETE CASCADE`).

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import edit, requires_edit_core, send
from chat_realtime import create_group
from sqlalchemy import Engine, text

pytestmark = [requires_postgres, requires_edit_core]


def _versions(engine: Engine, message_id: str) -> list[Any]:
    with engine.connect() as connection:
        return list(
            connection.execute(
                text(
                    "SELECT version, body, replaced_at, edited_by_user_id"
                    " FROM message_versions WHERE message_id = :id ORDER BY version"
                ),
                {"id": message_id},
            )
        )


def _stored(engine: Engine, message_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT body, edited_at, seq FROM messages WHERE id = :id"),
            {"id": message_id},
        ).one()


def test_cada_edicao_guarda_o_texto_substituido_em_ordem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Texto 0")

    for body in ("Texto 1", "Texto 2", "Texto 3"):
        response = edit(chat_app, conversation_id, sent["id"], "u-1", body)
        assert response.status_code == 200, response.text

    versions = _versions(clean_engine, sent["id"])
    assert [(v.version, v.body) for v in versions] == [
        (1, "Texto 0"),
        (2, "Texto 1"),
        (3, "Texto 2"),
    ]
    assert {v.edited_by_user_id for v in versions} == {"u-1"}
    replaced = [v.replaced_at for v in versions]
    assert replaced == sorted(replaced)
    stored = _stored(clean_engine, sent["id"])
    assert stored.body == "Texto 3"
    # A ultima versao foi substituida pela ultima edicao, no mesmo instante.
    assert stored.edited_at == versions[-1].replaced_at
    # A edicao nao muda o `seq` (R5).
    assert stored.seq == sent["seq"]


def test_repeticao_com_o_mesmo_texto_nao_grava_versao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")

    first = edit(chat_app, conversation_id, sent["id"], "u-1", "Bom dia!")
    again = edit(chat_app, conversation_id, sent["id"], "u-1", "Bom dia!")

    assert first.status_code == again.status_code == 200
    assert again.json()["data"]["editedAt"] == first.json()["data"]["editedAt"]
    assert [(v.version, v.body) for v in _versions(clean_engine, sent["id"])] == [
        (1, "Bom dia")
    ]


def test_edicao_recusada_nao_grava_versao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")

    refused = edit(chat_app, conversation_id, sent["id"], "u-2", "Boa tarde")

    assert refused.status_code == 409
    assert _versions(clean_engine, sent["id"]) == []


def test_expurgo_da_mensagem_leva_as_versoes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")
    assert edit(chat_app, conversation_id, sent["id"], "u-1", "Boa tarde").status_code == 200

    with clean_engine.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": sent["id"]})

    assert _versions(clean_engine, sent["id"]) == []
