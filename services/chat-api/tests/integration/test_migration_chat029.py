"""Migracao `20261217_chat029` (SPEC-029, T008; data-model.md): `message_attachments` e
`pending_file_unlinks`, com as restricoes do modelo de dados.

Desce ate a `20261218_chat_s027_presenca` e sobe de novo; no fim o banco volta a `head`, como os
outros testes esperam. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from chat_app import ChatTestApp
from chat_attachments import files, group, send
from chat_database import (
    SERVICE_ROOT,
    postgres_url,
    requires_postgres,
    truncate_except_general_channel,
)
from chat_threads import sent
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError

pytestmark = requires_postgres

REVISION = "20261217_chat029"
BEFORE = "20261218_chat_s027_presenca"
TABLES = {"message_attachments", "pending_file_unlinks"}


def _config() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


def _alembic(action: str, revision: str) -> None:
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = postgres_url()
    try:
        getattr(command, action)(_config(), revision)
    finally:
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous


@pytest.fixture
def engine_at_head(clean_engine: Engine) -> Iterator[Engine]:
    try:
        yield clean_engine
    finally:
        _alembic("upgrade", "head")
        truncate_except_general_channel(clean_engine)


def test_e_a_cabeca_sobre_a_s028() -> None:
    script = ScriptDirectory.from_config(_config())
    assert script.get_heads() == [REVISION]
    assert script.get_revision(REVISION).down_revision == BEFORE


def test_desce_e_sobe(engine_at_head: Engine) -> None:
    assert TABLES <= set(inspect(engine_at_head).get_table_names())

    _alembic("downgrade", BEFORE)
    assert not TABLES & set(inspect(engine_at_head).get_table_names())

    _alembic("upgrade", REVISION)
    assert TABLES <= set(inspect(engine_at_head).get_table_names())
    indexes = {
        index["name"]
        for index in inspect(engine_at_head).get_indexes("message_attachments")
    }
    assert "ix_message_attachments_verifying" in indexes


def _insert(engine: Engine, message_id: str, **overrides: object) -> None:
    values: dict[str, object] = {
        "id": str(uuid.uuid4()),
        "message_id": message_id,
        "position": 1,
        "file_id": f"f-{uuid.uuid4()}",
        "type": "image",
        "content_type": "image/jpeg",
        "size_bytes": 10,
        "name": None,
        "duration_seconds": None,
        "status": "available",
    }
    values.update(overrides)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO message_attachments (id, message_id, position, file_id, type, "
                "content_type, size_bytes, name, duration_seconds, status) VALUES (:id, "
                ":message_id, :position, :file_id, :type, :content_type, :size_bytes, :name, "
                ":duration_seconds, :status)"
            ),
            values,
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"position": 10},
        {"position": 0},
        {"type": "video"},
        {"status": "deleted"},
        {"size_bytes": 0},
        {"name": "x.jpg"},
        {"type": "audio", "content_type": "audio/mp4"},
        {"duration_seconds": 5},
        {"type": "audio", "content_type": "audio/mp4", "duration_seconds": 301},
    ],
)
def test_restricoes_do_anexo(
    chat_app: ChatTestApp, clean_engine: Engine, overrides: dict[str, object]
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-0")
    message = sent(send(chat_app, group_id, "dono", "image", files("f-0")))
    # `position` 0 ja e do primeiro anexo: UNIQUE (message_id, position).
    with pytest.raises(IntegrityError):
        _insert(clean_engine, message["id"], **overrides)


def test_mesmo_arquivo_duas_vezes_na_mensagem_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-0")
    message = sent(send(chat_app, group_id, "dono", "image", files("f-0")))

    with pytest.raises(IntegrityError):
        _insert(clean_engine, message["id"], file_id="f-0")


def test_anexo_sai_com_a_mensagem_e_o_pendente_fica(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-0")
    message = sent(send(chat_app, group_id, "dono", "image", files("f-0")))
    with clean_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO pending_file_unlinks (file_id, message_id) VALUES ('f-0', :id)"
            ),
            {"id": message["id"]},
        )
        connection.execute(
            text("DELETE FROM messages WHERE id = :id"), {"id": message["id"]}
        )
        attachments = connection.execute(
            text("SELECT count(*) FROM message_attachments")
        ).scalar_one()
        pending = connection.execute(
            text("SELECT count(*) FROM pending_file_unlinks")
        ).scalar_one()

    assert (attachments, pending) == (0, 1)
