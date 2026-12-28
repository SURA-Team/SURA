"""Edicao e exclusao simultaneas da mesma mensagem (SPEC-031, T052; pesquisa R5; D-031-1).

As duas travam a linha da mensagem (`SELECT ... FOR UPDATE`): a que chega depois espera o
commit da outra e le o que ela gravou. A mensagem nunca fica excluida com texto novo
visivel, e a edicao que chega depois da exclusao e recusada com 404 `MESSAGE_NOT_FOUND`.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import delete, edit, requires_edit_core, send
from chat_realtime import create_group, unit_of_work
from sqlalchemy import Engine, text

from chat_api.domain.message import DeletionReason

pytestmark = [requires_postgres, requires_edit_core]

BASE = "/api/v1/chat/conversations"
WAIT_SECONDS = 1.0


def _stored(engine: Engine, message_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT body, edited_at, deleted_at FROM messages WHERE id = :id"),
            {"id": message_id},
        ).one()


def _versions(engine: Engine, message_id: str) -> list[str]:
    with engine.connect() as connection:
        return [
            row.body
            for row in connection.execute(
                text(
                    "SELECT body FROM message_versions WHERE message_id = :id ORDER BY version"
                ),
                {"id": message_id},
            )
        ]


def _visible(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = chat_app.client.get(f"{BASE}/{conversation_id}/messages", headers=token(user_id))
    assert response.status_code == 200, response.text
    [item] = response.json()["data"]["items"]
    return item


def _seed(chat_app: ChatTestApp, engine: Engine) -> tuple[str, dict[str, Any]]:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = create_group(engine, "u-1", "u-2")
    return conversation_id, send(chat_app, conversation_id, token("u-1"), "Original")


def test_edicao_que_espera_a_exclusao_e_recusada_com_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, sent = _seed(chat_app, clean_engine)
    locked = threading.Event()
    release = threading.Event()

    def deletion() -> None:
        # A exclusao, pelos repositorios, segura a trava ate o sinal.
        with unit_of_work(clean_engine)() as repos:
            now = repos.messages.database_now()
            message = repos.messages.lock_for_change(
                conversation_id, sent["id"], since=now - timedelta(days=1)
            )
            assert message is not None and not message.is_deleted
            locked.set()
            assert release.wait(10)
            repos.messages.save_deletion(
                message.id,
                deleted_at=repos.messages.database_now(),
                deleted_by_user_id="u-1",
                reason=DeletionReason.AUTHOR,
            )

    with ThreadPoolExecutor(max_workers=2) as pool:
        holder = pool.submit(deletion)
        assert locked.wait(10)
        late_edit = pool.submit(edit, chat_app, conversation_id, sent["id"], "u-1", "Novo")
        # Enquanto a exclusao segura a trava, a edicao nao termina.
        threading.Event().wait(WAIT_SECONDS)
        assert not late_edit.done()
        release.set()
        holder.result(timeout=10)
        response = late_edit.result(timeout=10)

    assert response.status_code == 404, response.text
    assert response.json()["error"]["code"] == "MESSAGE_NOT_FOUND"
    stored = _stored(clean_engine, sent["id"])
    assert stored.deleted_at is not None
    assert (stored.body, stored.edited_at) == ("Original", None)
    assert _versions(clean_engine, sent["id"]) == []


def test_exclusao_que_espera_a_edicao_esconde_o_texto_novo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, sent = _seed(chat_app, clean_engine)
    locked = threading.Event()
    release = threading.Event()

    def edition() -> None:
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
            repos.messages.save_edit(message.id, "Novo sigiloso", edited_at)

    with ThreadPoolExecutor(max_workers=2) as pool:
        holder = pool.submit(edition)
        assert locked.wait(10)
        late_delete = pool.submit(delete, chat_app, conversation_id, sent["id"], "u-1")
        threading.Event().wait(WAIT_SECONDS)
        assert not late_delete.done()
        release.set()
        holder.result(timeout=10)
        response = late_delete.result(timeout=10)

    assert response.status_code == 200, response.text
    assert "sigiloso" not in response.text
    assert response.json()["data"]["deletion"]["by"] == "author"
    # O texto novo fica guardado (ADR-059, item 5), mas nenhuma leitura o mostra.
    stored = _stored(clean_engine, sent["id"])
    assert stored.deleted_at is not None
    assert stored.body == "Novo sigiloso"
    assert _versions(clean_engine, sent["id"]) == ["Original"]
    for user_id in ("u-1", "u-2"):
        item = _visible(chat_app, conversation_id, user_id)
        assert "body" not in item
        assert item["deletion"]["by"] == "author"


def test_edicoes_e_exclusao_ao_mesmo_tempo_nunca_deixam_texto_visivel_na_excluida(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, sent = _seed(chat_app, clean_engine)
    bodies = [f"Edicao {n}" for n in range(1, 6)]

    def change(index: int) -> Any:
        if index == 2:
            return delete(chat_app, conversation_id, sent["id"], "u-1")
        return edit(chat_app, conversation_id, sent["id"], "u-1", bodies[index])

    with ThreadPoolExecutor(max_workers=len(bodies)) as pool:
        responses = list(pool.map(change, range(len(bodies))))

    deletion = responses[2]
    assert deletion.status_code == 200, deletion.text
    edits = [r for i, r in enumerate(responses) if i != 2]
    # Cada edicao ou entrou antes da exclusao (200) ou depois dela (404).
    assert {r.status_code for r in edits} <= {200, 404}
    stored = _stored(clean_engine, sent["id"])
    assert stored.deleted_at is not None
    accepted = sum(r.status_code == 200 for r in edits)
    # Uma versao por edicao aceita; nenhuma gravada depois da exclusao.
    assert len(_versions(clean_engine, sent["id"])) == accepted
    if accepted:
        assert stored.edited_at is not None and stored.edited_at <= stored.deleted_at
    for user_id in ("u-1", "u-2"):
        item = _visible(chat_app, conversation_id, user_id)
        assert "body" not in item and "editedAt" not in item
        assert item["deletion"]["by"] == "author"
