"""Album de imagens (SPEC-029, T018; cenarios 1.3 e 1.4; pesquisa R2 e R3). Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_attachments import files, group, rows, send
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_threads import sent
from sqlalchemy import Engine

pytestmark = requires_postgres


def _count_messages(engine: Engine) -> int:
    [(count,)] = rows(engine, "SELECT count(*) FROM messages")
    return count


def test_cenario_1_3_album_de_10_imagens_na_ordem_do_envio(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    file_ids = [chat_app.files.put(f"f-{index}") for index in range(10)]

    message = sent(send(chat_app, group_id, "dono", "image", files(*file_ids)))

    assert len(message["attachments"]) == 10
    stored = rows(
        clean_engine,
        "SELECT file_id, position FROM message_attachments WHERE message_id = :id "
        "ORDER BY position",
        id=message["id"],
    )
    assert stored == [(file_id, index) for index, file_id in enumerate(file_ids)]
    assert [item["id"] for item in message["attachments"]] == [
        row[0]
        for row in rows(
            clean_engine,
            "SELECT id::text FROM message_attachments WHERE message_id = :id "
            "ORDER BY position",
            id=message["id"],
        )
    ]


def test_cenario_1_4_onze_imagens_sao_recusadas_sem_gravar_nem_vincular(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    file_ids = [chat_app.files.put(f"f-{index}") for index in range(11)]

    error = assert_error(
        send(chat_app, group_id, "dono", "image", files(*file_ids)),
        400,
        "VALIDATION_ERROR",
    )

    assert error["details"] == {"field": "attachments"}
    assert _count_messages(clean_engine) == 0
    assert chat_app.files.linked == []


def test_um_arquivo_recusado_no_album_desfaz_os_vinculos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")
    chat_app.files.put("f-2")
    # O terceiro e de outra pessoa: o vinculo responde 404.
    chat_app.files.put("f-3")

    def refuse_third(file_id, message_id, author, correlation_id, *, access_token=None):  # type: ignore[no-untyped-def]
        if file_id == "f-3":
            return False
        return original(
            file_id, message_id, author, correlation_id, access_token=access_token
        )

    original = chat_app.files.link
    chat_app.files.link = refuse_third  # type: ignore[method-assign]

    assert_error(
        send(chat_app, group_id, "dono", "image", files("f-1", "f-2", "f-3")),
        400,
        "VALIDATION_ERROR",
    )

    assert _count_messages(clean_engine) == 0
    assert chat_app.files.links == set()
    assert sorted(file_id for file_id, _ in chat_app.files.unlinked) == ["f-1", "f-2"]


def test_mesmo_arquivo_duas_vezes_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")

    assert_error(
        send(chat_app, group_id, "dono", "image", files("f-1", "f-1")),
        400,
        "VALIDATION_ERROR",
    )
    assert _count_messages(clean_engine) == 0
