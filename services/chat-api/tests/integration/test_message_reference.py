"""Referencia a mensagem de origem de uma tarefa (SPEC-030, T069; cenarios 5.3 e 5.6;
N10; pesquisa R7). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_edit import delete
from chat_pins import assert_error
from chat_realtime import create_group
from chat_receipts import join, leave, send
from chat_task_notices import reference, remove_by_moderation
from sqlalchemy import Engine

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("u-1", "u-2", "u-9"):
        chat_app.users.put(user_id)
    return create_group(engine, "u-1", "u-2")


def test_cenario_5_3_quem_participa_abre(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine)
    message = send(clean_engine, group_id, "u-1")

    response = reference(chat_app, group_id, message.id, "u-2")

    assert response.status_code == 200
    assert response.json()["data"]["state"] == "available"


def test_cenario_5_3_quem_nao_participa_recebe_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    message = send(clean_engine, group_id, "u-1")

    response = reference(chat_app, group_id, message.id, "u-9")

    assert_error(response, 404, "CONVERSATION_NOT_FOUND")


def test_cenario_5_3_mensagem_de_antes_da_entrada_recebe_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    before = send(clean_engine, group_id, "u-1")
    join(clean_engine, group_id, "u-9")
    after = send(clean_engine, group_id, "u-1")

    assert_error(reference(chat_app, group_id, before.id, "u-9"), 404, "MESSAGE_NOT_FOUND")
    assert reference(chat_app, group_id, after.id, "u-9").status_code == 200


def test_cenario_5_3_quem_saiu_abre_so_o_que_viu(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    seen = send(clean_engine, group_id, "u-1")
    leave(clean_engine, group_id, "u-2")
    unseen = send(clean_engine, group_id, "u-1")

    assert reference(chat_app, group_id, seen.id, "u-2").status_code == 200
    assert_error(reference(chat_app, group_id, unseen.id, "u-2"), 404, "MESSAGE_NOT_FOUND")


def test_mensagem_de_outra_conversa_ou_inexistente_recebe_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    other_id = create_group(clean_engine, "u-1", "u-2")
    elsewhere = send(clean_engine, other_id, "u-1")

    assert_error(reference(chat_app, group_id, elsewhere.id, "u-2"), 404, "MESSAGE_NOT_FOUND")
    assert_error(
        reference(chat_app, group_id, "00000000-0000-0000-0000-000000000000", "u-2"),
        404,
        "MESSAGE_NOT_FOUND",
    )


def test_cenario_5_6_apagada_pelo_autor(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine)
    message = send(clean_engine, group_id, "u-1")
    assert delete(chat_app, group_id, message.id, "u-1").status_code in (200, 204)

    response = reference(chat_app, group_id, message.id, "u-2")

    assert response.status_code == 200
    assert response.json()["data"]["state"] == "deleted"


def test_cenario_5_6_removida_pela_moderacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    message = send(clean_engine, group_id, "u-1")
    remove_by_moderation(clean_engine, message.id)

    response = reference(chat_app, group_id, message.id, "u-2")

    assert response.status_code == 200
    assert response.json()["data"]["state"] == "removed"
