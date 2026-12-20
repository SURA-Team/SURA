"""O que cada leitura mostra dos anexos (SPEC-029, T013; cenarios 1.5 e 1.10; pesquisa
R4): `verifying` e `available` para todos, `rejected` so para o autor, sem URL nem
`fileId`, e nada na mensagem excluida. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_attachments import files, group, message_of, send
from chat_database import requires_postgres
from chat_pins import conversation, pin
from chat_saved import favorite, favorites_data
from chat_threads import delete_message, sent
from sqlalchemy import Engine, text

pytestmark = requires_postgres


def _album(chat_app: ChatTestApp, engine: Engine) -> tuple[str, str]:
    group_id = group(chat_app, engine)
    for file_id in ("f-ok", "f-ruim"):
        chat_app.files.put(file_id)
    message = sent(send(chat_app, group_id, "dono", "image", files("f-ok", "f-ruim")))
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE message_attachments SET status = 'rejected' "
                "WHERE message_id = :id AND file_id = 'f-ruim'"
            ),
            {"id": message["id"]},
        )
    return group_id, message["id"]


def test_reprovado_no_album_so_aparece_para_o_autor(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _album(chat_app, clean_engine)

    own = message_of(chat_app, group_id, message_id, "dono")["attachments"]
    other = message_of(chat_app, group_id, message_id, "u-ana")["attachments"]

    assert [item["status"] for item in own] == ["available", "rejected"]
    assert [item["status"] for item in other] == ["available"]
    assert all("fileId" not in item and "url" not in item for item in own + other)


def test_favorita_mostra_os_anexos_visiveis(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _album(chat_app, clean_engine)

    assert favorite(chat_app, group_id, message_id, "u-ana").status_code in (200, 204)
    [item] = favorites_data(chat_app, "u-ana")["items"]

    message = item.get("message", item)
    assert [attachment["status"] for attachment in message["attachments"]] == [
        "available"
    ]


def test_fixada_mostra_os_anexos_sem_o_reprovado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _album(chat_app, clean_engine)

    response = pin(chat_app, group_id, message_id, "dono")
    assert response.status_code in (200, 204), response.text
    [pinned] = conversation(chat_app, group_id, "u-ana")["pinnedMessages"]

    assert [item["status"] for item in pinned["message"]["attachments"]] == [
        "available"
    ]


def test_mensagem_excluida_nao_tem_anexos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _album(chat_app, clean_engine)

    delete_message(chat_app, group_id, message_id, "dono")

    for user_id in ("dono", "u-ana"):
        assert "attachments" not in message_of(chat_app, group_id, message_id, user_id)


def test_so_reprovados_omitem_o_campo_para_os_outros(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")
    message = sent(send(chat_app, group_id, "dono", "image", files("f-1")))
    with clean_engine.begin() as connection:
        connection.execute(text("UPDATE message_attachments SET status = 'rejected'"))

    assert "attachments" not in message_of(chat_app, group_id, message["id"], "u-ana")
