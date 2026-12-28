"""Migracao `chat033`: coluna `search_text` e indice GIN parcial (SPEC-033, T005).

Desce ate `20261210_chat034` (coluna e indice somem, as mensagens ficam), sobe de novo
(coluna nula, indice parcial criado com a expressao e a condicao do data-model.md) e
confere que o plano da consulta de texto usa o indice. No fim, o banco volta a `head`.
Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from chat_database import (
    SERVICE_ROOT,
    postgres_url,
    requires_postgres,
    truncate_except_general_channel,
)
from chat_history import seed_messages
from chat_realtime import create_group
from sqlalchemy import Engine, inspect, text

pytestmark = requires_postgres

BEFORE = "20261210_chat034"
TARGET = "20261217_chat033"


def _alembic(action: str, revision: str) -> None:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = postgres_url()
    try:
        getattr(command, action)(config, revision)
    finally:
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous


@pytest.fixture
def migrated(clean_engine: Engine) -> Iterator[Engine]:
    try:
        yield clean_engine
    finally:
        _alembic("upgrade", "head")
        truncate_except_general_channel(clean_engine)


def _columns(engine: Engine) -> set[str]:
    return {column["name"] for column in inspect(engine).get_columns("messages")}


def _index_definition(engine: Engine) -> str | None:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT indexdef FROM pg_indexes WHERE indexname = 'ix_messages_search_text'")
        ).scalar_one_or_none()


def test_desce_e_sobe_com_coluna_e_indice_parcial(migrated: Engine) -> None:
    conversation_id = create_group(migrated, "u-1", "u-2")
    seed_messages(migrated, conversation_id, "u-1", 3)

    _alembic("downgrade", BEFORE)
    assert "search_text" not in _columns(migrated)
    assert _index_definition(migrated) is None

    _alembic("upgrade", TARGET)
    assert "search_text" in _columns(migrated)
    definition = _index_definition(migrated)
    assert definition is not None
    assert "USING gin" in definition
    assert "to_tsvector('simple'::regconfig, search_text)" in definition
    assert "deleted_at IS NULL" in definition and "search_text IS NOT NULL" in definition
    with migrated.connect() as connection:
        # A migracao nao preenche: a rotina `backfill_search_text` faz isso (R2).
        assert connection.execute(
            text("SELECT count(*) FROM messages WHERE search_text IS NULL")
        ).scalar_one() == 3


def test_texto_com_espaco_nas_pontas_e_recusado(migrated: Engine) -> None:
    conversation_id = create_group(migrated, "u-1", "u-2")
    seed_messages(migrated, conversation_id, "u-1", 1)
    with (
        pytest.raises(Exception, match="ck_messages_search_text_trimmed"),
        migrated.begin() as connection,
    ):
        connection.execute(text("UPDATE messages SET search_text = ' oi '"))


def test_consulta_de_texto_usa_o_indice(migrated: Engine) -> None:
    conversation_id = create_group(migrated, "u-1", "u-2")
    seed_messages(migrated, conversation_id, "u-1", 50)
    with migrated.begin() as connection:
        connection.execute(text("UPDATE messages SET search_text = 'mensagem ' || seq"))
        connection.execute(text("ANALYZE messages"))
        connection.execute(text("SET LOCAL enable_seqscan = off"))
        plan = "\n".join(
            connection.execute(
                text(
                    "EXPLAIN SELECT id FROM messages"
                    " WHERE deleted_at IS NULL AND search_text IS NOT NULL"
                    " AND to_tsvector('simple'::regconfig, search_text)"
                    " @@ to_tsquery('simple'::regconfig, :q)"
                ),
                {"q": "mensagem:* <-> 4:*"},
            ).scalars()
        )
    assert "ix_messages_search_text" in plan
