"""Migracao `20261218_chat030` (SPEC-030, T005; modelo de dados).

Desce ate a `chat_s028_avisos` e sobe de novo; confere as restricoes `CHECK` novas de `messages` e
o `ON DELETE CASCADE` de `message_reactions` e `task_notices` (expurgo, ADR-059). No fim o
banco volta a `head`, como os outros testes esperam. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from chat_database import (
    SERVICE_ROOT,
    postgres_url,
    requires_postgres,
    truncate_except_general_channel,
)
from chat_realtime import create_group, unit_of_work
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError

pytestmark = requires_postgres

REVISION = "20261218_chat030"
BEFORE = "chat_s028_avisos"
NEW_COLUMNS = {
    "mentions",
    "reply_to_message_id",
    "thread_root_id",
    "sticker_id",
    "task_id",
    "task_title",
}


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


def _message(engine: Engine) -> tuple[str, str]:
    group_id = create_group(engine, "dono", "u-2")
    with unit_of_work(engine)() as repos:
        message, _ = repos.messages.append(group_id, "dono", str(uuid.uuid4()), "oi")
    return group_id, message.id


def test_vem_sobre_a_034_e_e_a_cabeca() -> None:
    script = ScriptDirectory.from_config(_config())
    # A `chat_s028_thread` (SPEC-028 com a 030) veio depois, com uma cabeca so.
    assert len(script.get_heads()) == 1
    assert script.get_revision(REVISION).down_revision == BEFORE


def test_desce_e_sobe(engine_at_head: Engine) -> None:
    _alembic("downgrade", BEFORE)
    tables = set(inspect(engine_at_head).get_table_names())
    columns = {c["name"] for c in inspect(engine_at_head).get_columns("messages")}
    assert not {"message_reactions", "task_notices"} & tables
    assert not NEW_COLUMNS & columns

    _alembic("upgrade", REVISION)
    tables = set(inspect(engine_at_head).get_table_names())
    columns = {c["name"] for c in inspect(engine_at_head).get_columns("messages")}
    assert {"message_reactions", "task_notices"} <= tables
    assert NEW_COLUMNS <= columns


@pytest.mark.parametrize(
    "assignment",
    [
        # Citar e responder em thread sao excludentes.
        "reply_to_message_id = gen_random_uuid(), thread_root_id = gen_random_uuid()",
        # Figurinha sem id, e id fora da figurinha.
        "kind = 'sticker'",
        "sticker_id = 'sura-01'",
        # Aviso de tarefa sem titulo, e tarefa fora do aviso.
        "kind = 'taskCreated', body = NULL, task_id = 't-1'",
        "task_id = 't-1', task_title = 'Limpar'",
        # Mencoes so em texto.
        "kind = 'sticker', body = NULL, sticker_id = 'sura-01', mentions = '[]'::jsonb",
    ],
)
def test_restricoes_check(engine_at_head: Engine, assignment: str) -> None:
    _, message_id = _message(engine_at_head)
    with pytest.raises(IntegrityError), engine_at_head.begin() as connection:
        connection.execute(
            text(f"UPDATE messages SET {assignment} WHERE id = :id"), {"id": message_id}
        )


def test_figurinha_e_aviso_validos_passam(engine_at_head: Engine) -> None:
    _, message_id = _message(engine_at_head)
    with engine_at_head.begin() as connection:
        connection.execute(
            text(
                "UPDATE messages SET kind = 'sticker', body = NULL, sticker_id = 'sura-01'"
                " WHERE id = :id"
            ),
            {"id": message_id},
        )


def test_reacao_uma_por_pessoa_e_cascade_do_expurgo(engine_at_head: Engine) -> None:
    group_id, message_id = _message(engine_at_head)
    with engine_at_head.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO message_reactions VALUES (:m, 'u-2', 'x', now()),"
                " (:m, 'dono', 'y', now())"
            ),
            {"m": message_id},
        )
        connection.execute(
            text("INSERT INTO task_notices VALUES (:c, 't-1', :m, now())"),
            {"c": group_id, "m": message_id},
        )
    with pytest.raises(IntegrityError), engine_at_head.begin() as connection:
        connection.execute(
            text("INSERT INTO message_reactions VALUES (:m, 'u-2', 'z', now())"),
            {"m": message_id},
        )

    with engine_at_head.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": message_id})
        reactions = connection.execute(text("SELECT count(*) FROM message_reactions")).scalar()
        notices = connection.execute(text("SELECT count(*) FROM task_notices")).scalar()
    assert (reactions, notices) == (0, 0)
