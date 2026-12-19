"""Migracao dos recibos `20261210_chat_s025_recibos` (SPEC-025, T006).

Desce e sobe sem erro sobre a `chat032`, preenche `delivered_seq` com o `last_read_seq` de
cada periodo e recusa `read_at` anterior a `delivered_at`. Roda com
`CHAT_TEST_POSTGRES_URL`; no fim, o banco volta a cabeca das migracoes.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from chat_database import SERVICE_ROOT, postgres_url, requires_postgres
from chat_receipts import open_conversation, send
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres

REVISION = "20261210_chat_s025_recibos"
PREVIOUS = "chat_s026_historico"
T0 = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def _config() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def alembic_config(clean_engine: Engine) -> Iterator[Config]:
    previous = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = postgres_url()
    config = _config()
    try:
        yield config
    finally:
        # O banco dos outros testes fica sempre na cabeca.
        command.upgrade(config, "head")
        if previous is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous


def test_a_migracao_vem_depois_da_s026_e_antes_da_034() -> None:
    script = ScriptDirectory.from_config(_config())

    # Uma cabeca so: a SPEC-034 entrou depois, sobre os recibos (e a SPEC-033, a SPEC-028 e a
    # SPEC-030, sobre ela).
    [head] = script.get_heads()
    assert "20261210_chat034" in {rev.revision for rev in script.walk_revisions("base", head)}
    assert script.get_revision("20261210_chat034").down_revision == REVISION
    assert script.get_revision(REVISION).down_revision == PREVIOUS


def test_desce_e_sobe_e_preenche_delivered_seq_com_last_read_seq(
    clean_engine: Engine, alembic_config: Config
) -> None:
    conversation_id = open_conversation(clean_engine, ConversationType.GROUP, "u-a", "u-b")
    for _ in range(3):
        send(clean_engine, conversation_id, "u-a")

    command.downgrade(alembic_config, PREVIOUS)
    assert "message_receipts" not in inspect(clean_engine).get_table_names()
    with clean_engine.begin() as connection:
        for user_id, last_read_seq in (("u-a", 3), ("u-b", 2)):
            connection.execute(
                text(
                    "UPDATE conversation_participants SET last_read_seq = :seq"
                    " WHERE conversation_id = :c AND user_id = :u"
                ),
                {"c": conversation_id, "u": user_id, "seq": last_read_seq},
            )

    command.upgrade(alembic_config, REVISION)

    with clean_engine.connect() as connection:
        marks = dict(
            connection.execute(
                text(
                    "SELECT user_id, delivered_seq FROM conversation_participants"
                    " WHERE conversation_id = :c"
                ),
                {"c": conversation_id},
            ).all()
        )
    assert marks == {"u-a": 3, "u-b": 2}
    assert "message_receipts" in inspect(clean_engine).get_table_names()


def test_recusa_read_at_anterior_a_delivered_at(clean_engine: Engine) -> None:
    conversation_id = open_conversation(clean_engine, ConversationType.GROUP, "u-a", "u-b")
    message = send(clean_engine, conversation_id, "u-a")
    insert = text(
        "INSERT INTO message_receipts"
        " (message_id, recipient_user_id, conversation_id, delivered_at, read_at)"
        " VALUES (:m, :u, :c, :delivered, :read)"
    )
    params = {"m": message.id, "c": conversation_id, "delivered": T0}

    with pytest.raises(IntegrityError), clean_engine.begin() as connection:
        connection.execute(insert, {**params, "u": "u-b", "read": T0 - timedelta(seconds=1)})

    # A mesma hora e aceita, e a chave nao repete o par mensagem e destinatario.
    with clean_engine.begin() as connection:
        connection.execute(insert, {**params, "u": "u-b", "read": T0})
    with pytest.raises(IntegrityError), clean_engine.begin() as connection:
        connection.execute(insert, {**params, "u": "u-b", "read": None})
    with pytest.raises(IntegrityError), clean_engine.begin() as connection:
        connection.execute(
            insert, {**params, "m": str(uuid.uuid4()), "u": "u-c", "read": None}
        )
