"""Anexos no expurgo e desvinculos pendentes (SPEC-029, T022; pesquisa R6; ADR-059, item
4) e a compensacao do envio que falha (R2, passo 6). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp
from chat_attachments import files, group, pending_unlinks, rows, send
from chat_database import requires_postgres
from chat_realtime import unit_of_work
from chat_threads import sent
from sqlalchemy import Engine, text

from chat_api.application.attachment_purge import AttachmentPurgeExtension
from chat_api.application.message_purge import MessagePurge
from chat_api.infrastructure.postgres_message_repository import (
    PostgresMessageRepository,
)

pytestmark = requires_postgres


def _age_all(engine: Engine, months: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE messages SET created_at = now() - make_interval(months => :m)"
            ),
            {"m": months},
        )


def _purge(engine: Engine) -> MessagePurge:
    return MessagePurge(
        unit_of_work(engine),
        retention_months=60,
        batch_size=500,
        extensions=(AttachmentPurgeExtension(),),
    )


def test_expurgo_apaga_os_anexos_e_desfaz_os_vinculos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    for file_id in ("f-1", "f-2"):
        chat_app.files.put(file_id)
    message = sent(send(chat_app, group_id, "dono", "image", files("f-1", "f-2")))
    _age_all(clean_engine, 61)

    report = _purge(clean_engine).run()

    assert report.deleted == 1
    assert rows(clean_engine, "SELECT count(*) FROM message_attachments") == [(0,)]
    assert sorted(rows(clean_engine, "SELECT file_id FROM pending_file_unlinks")) == [
        ("f-1",),
        ("f-2",),
    ]

    unlinks = pending_unlinks(clean_engine, chat_app.files).run()

    assert (unlinks.done, unlinks.pending) == (2, 0)
    assert sorted(chat_app.files.unlinked) == [
        ("f-1", message["id"]),
        ("f-2", message["id"]),
    ]
    assert rows(clean_engine, "SELECT count(*) FROM pending_file_unlinks") == [(0,)]


def test_desvinculo_que_falha_fica_para_a_proxima_passagem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")
    sent(send(chat_app, group_id, "dono", "image", files("f-1")))
    _age_all(clean_engine, 61)
    _purge(clean_engine).run()
    chat_app.files.unlink_down = True

    first = pending_unlinks(clean_engine, chat_app.files).run()

    assert (first.done, first.pending) == (0, 1)
    assert rows(clean_engine, "SELECT attempts FROM pending_file_unlinks") == [(1,)]

    chat_app.files.unlink_down = False
    second = pending_unlinks(clean_engine, chat_app.files).run()

    assert (second.done, second.pending) == (1, 0)
    assert rows(clean_engine, "SELECT count(*) FROM pending_file_unlinks") == [(0,)]


def test_mensagem_nova_fica_com_os_anexos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")
    sent(send(chat_app, group_id, "dono", "image", files("f-1")))

    assert _purge(clean_engine).run().deleted == 0
    assert rows(clean_engine, "SELECT count(*) FROM message_attachments") == [(1,)]
    assert rows(clean_engine, "SELECT count(*) FROM pending_file_unlinks") == [(0,)]


def test_gravacao_que_falha_desfaz_os_vinculos(
    chat_app: ChatTestApp, clean_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")

    def broken(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise RuntimeError("falha simulada")

    monkeypatch.setattr(PostgresMessageRepository, "append", broken)
    with pytest.raises(RuntimeError):
        send(chat_app, group_id, "dono", "image", files("f-1"))

    assert chat_app.files.links == set()
    assert len(chat_app.files.unlinked) == 1
    assert rows(clean_engine, "SELECT count(*) FROM messages") == [(0,)]


def test_compensacao_sem_o_servico_de_arquivos_fica_pendente(
    chat_app: ChatTestApp, clean_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")
    chat_app.files.unlink_down = True

    def broken(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise RuntimeError("falha simulada")

    monkeypatch.setattr(PostgresMessageRepository, "append", broken)
    with pytest.raises(RuntimeError):
        send(chat_app, group_id, "dono", "image", files("f-1"))

    assert rows(clean_engine, "SELECT file_id FROM pending_file_unlinks") == [("f-1",)]
