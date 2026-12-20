"""Migração `chat_s028_thread` (SPEC-028 com a SPEC-030, N7): o índice parcial das
respostas em thread do contador de não lidas.

Desce até a `20261218_chat030` e sobe de novo; no fim o banco volta a `head`, como os
outros testes esperam. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import os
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
from sqlalchemy import Engine, inspect

pytestmark = requires_postgres

REVISION = "chat_s028_thread"
BEFORE = "20261218_chat030"
INDEX = "ix_messages_thread_seq"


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


def _indexes(engine: Engine) -> set[str]:
    return {index["name"] for index in inspect(engine).get_indexes("messages")}


def test_vem_sobre_a_030() -> None:
    script = ScriptDirectory.from_config(_config())
    # Uma ponta so: a migracao da SPEC-027 vem sobre esta, e a da SPEC-029 sobre a 027.
    assert len(script.get_heads()) == 1
    assert script.get_revision(REVISION).down_revision == BEFORE


def test_desce_e_sobe(engine_at_head: Engine) -> None:
    assert INDEX in _indexes(engine_at_head)

    _alembic("downgrade", BEFORE)
    assert INDEX not in _indexes(engine_at_head)

    _alembic("upgrade", REVISION)
    assert INDEX in _indexes(engine_at_head)
