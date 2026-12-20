"""Cenario 3.6 (SPEC-030, T047; DEC-003 q2): no canal geral, quem so le nao responde em
thread nem cita, direto na API; quem publica responde. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import PUBLISH_GENERAL, assert_error, send
from chat_reactions import general_channel_with
from chat_threads import list_items, send_reply, sent, thread_of
from sqlalchemy import Engine, text

pytestmark = requires_postgres


def _channel(chat_app: ChatTestApp, engine: Engine) -> tuple[str, str]:
    for user_id in ("u-comunicacao", "u-leitor"):
        chat_app.users.put(user_id)
    channel_id = general_channel_with(engine, "u-comunicacao", "u-leitor")
    aviso = send(chat_app, channel_id, "u-comunicacao", PUBLISH_GENERAL, body="Aviso geral")
    return channel_id, aviso["id"]


def _count(engine: Engine, channel_id: str) -> int:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT count(*) FROM messages WHERE conversation_id = CAST(:id AS uuid)"),
            {"id": channel_id},
        ).scalar_one()


def test_cenario_3_6_quem_so_le_nao_responde_em_thread(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    channel_id, aviso_id = _channel(chat_app, clean_engine)

    response = send_reply(chat_app, channel_id, "u-leitor", "Duvida", thread_root=aviso_id)

    assert_error(response, 403, "FORBIDDEN")
    assert _count(clean_engine, channel_id) == 1


def test_quem_so_le_nao_cita_no_canal_geral(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    channel_id, aviso_id = _channel(chat_app, clean_engine)

    response = send_reply(chat_app, channel_id, "u-leitor", "Duvida", reply_to=aviso_id)

    assert_error(response, 403, "FORBIDDEN")


def test_quem_publica_responde_em_thread_e_quem_le_abre_a_thread(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    channel_id, aviso_id = _channel(chat_app, clean_engine)

    reply = sent(
        send_reply(
            chat_app, channel_id, "u-comunicacao", "Detalhe", PUBLISH_GENERAL, thread_root=aviso_id
        )
    )

    page = thread_of(chat_app, channel_id, aviso_id, "u-leitor")
    assert page.status_code == 200, page.text
    assert [item["id"] for item in page.json()["data"]["items"]] == [reply["id"]]
    assert list_items(chat_app, channel_id, "u-leitor")[-1]["thread"]["replyCount"] == 1
