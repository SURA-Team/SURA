"""Edicoes simultaneas da mesma mensagem (SPEC-031, T029; pesquisa R5).

A edicao trava a linha da mensagem (`SELECT ... FOR UPDATE`): a segunda espera o commit
da primeira, le o texto que ela gravou e o guarda como versao. As duas ficam como
versoes, em ordem, sem numero repetido, e o texto final e o da ultima gravada.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import edit, requires_edit_core, send
from chat_realtime import create_group, unit_of_work
from sqlalchemy import Engine, text

pytestmark = [requires_postgres, requires_edit_core]

WAIT_SECONDS = 1.0


def _versions(engine: Engine, message_id: str) -> list[Any]:
    with engine.connect() as connection:
        return list(
            connection.execute(
                text(
                    "SELECT version, body, replaced_at FROM message_versions"
                    " WHERE message_id = :id ORDER BY version"
                ),
                {"id": message_id},
            )
        )


def _stored(engine: Engine, message_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT body, edited_at FROM messages WHERE id = :id"), {"id": message_id}
        ).one()


def test_a_segunda_edicao_espera_a_trava_e_guarda_o_texto_da_primeira(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Original")
    locked = threading.Event()
    release = threading.Event()

    def first_edit() -> None:
        # A primeira edicao, pelos repositorios, segura a trava ate o sinal.
        with unit_of_work(clean_engine)() as repos:
            now = repos.messages.database_now()
            message = repos.messages.lock_for_change(
                conversation_id, sent["id"], since=now - timedelta(days=1)
            )
            assert message is not None and message.body == "Original"
            locked.set()
            assert release.wait(10)
            edited_at = repos.messages.database_now()
            repos.message_versions.append(
                message.id, message.body, replaced_at=edited_at, edited_by_user_id="u-1"
            )
            repos.messages.save_edit(message.id, "Primeira", edited_at)

    with ThreadPoolExecutor(max_workers=2) as pool:
        holder = pool.submit(first_edit)
        assert locked.wait(10)
        second = pool.submit(edit, chat_app, conversation_id, sent["id"], "u-1", "Segunda")
        # Enquanto a primeira segura a trava, a segunda nao termina.
        threading.Event().wait(WAIT_SECONDS)
        assert not second.done()
        release.set()
        holder.result(timeout=10)
        response = second.result(timeout=10)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["body"] == "Segunda"
    assert [(v.version, v.body) for v in _versions(clean_engine, sent["id"])] == [
        (1, "Original"),
        (2, "Primeira"),
    ]
    assert _stored(clean_engine, sent["id"]).body == "Segunda"


def test_edicoes_simultaneas_ficam_todas_como_versoes_em_ordem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Original")
    bodies = [f"Edicao {n}" for n in range(1, 7)]

    with ThreadPoolExecutor(max_workers=len(bodies)) as pool:
        responses = list(
            pool.map(lambda body: edit(chat_app, conversation_id, sent["id"], "u-1", body), bodies)
        )

    assert [r.status_code for r in responses] == [200] * len(bodies)
    versions = _versions(clean_engine, sent["id"])
    stored = _stored(clean_engine, sent["id"])
    # Uma versao por edicao, numeradas de 1 em diante, sem lacuna nem repeticao.
    assert [v.version for v in versions] == list(range(1, len(bodies) + 1))
    assert versions[0].body == "Original"
    # Cada texto aparece uma vez: substituido (versao) ou final (o da ultima gravada).
    assert sorted([v.body for v in versions[1:]] + [stored.body]) == sorted(bodies)
    replaced = [v.replaced_at for v in versions]
    assert replaced == sorted(replaced)
    assert stored.edited_at == replaced[-1]
    # A resposta de quem gravou por ultimo traz o texto final.
    last = max(responses, key=lambda r: r.json()["data"]["editedAt"])
    assert last.json()["data"]["body"] == stored.body
