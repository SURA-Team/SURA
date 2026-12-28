"""Migracao `chat_s026_historico`: preenchimento dos limites dos periodos (SPEC-026, T005).

Sobe ate `20261202_chat002`, grava periodos e mensagens, sobe ate `chat_s026_historico` e
confere `joined_seq` e `left_seq` pela regra do data-model.md; desce e sobe de novo. No
fim, o banco volta a `head`, como os outros testes esperam. Roda com
`CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
from alembic import command
from alembic.config import Config
from chat_database import (
    SERVICE_ROOT,
    postgres_url,
    requires_postgres,
    truncate_except_general_channel,
)
from sqlalchemy import Engine, inspect, text

pytestmark = requires_postgres

BEFORE = "20261202_chat002"
TARGET = "chat_s026_historico"
T0 = datetime(2026, 11, 1, 12, 0, tzinfo=UTC)


def _at(minutes: float) -> datetime:
    return T0 + timedelta(minutes=minutes)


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
def at_chat002(clean_engine: Engine) -> Iterator[Engine]:
    """Banco limpo, descido ate a `chat002`; volta a `head` no fim."""

    _alembic("downgrade", BEFORE)
    try:
        yield clean_engine
    finally:
        # Sobe antes de limpar: a limpeza conhece as tabelas da cabeca (SPEC-032 e SPEC-034).
        _alembic("upgrade", "head")
        truncate_except_general_channel(clean_engine)


def _seed(engine: Engine) -> str:
    """Mensagens 1 a 4 e cinco periodos, nas datas de `_at`."""

    conversation_id = str(uuid.uuid4())
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO conversations (id, type, name, created_by, created_at,"
                " last_activity_at, last_seq)"
                " VALUES (:id, 'group', 'Grupo', 'user-a', :at, :at, 4)"
            ),
            {"id": conversation_id, "at": _at(0)},
        )
        for seq, minute in [(1, 1), (2, 2), (3, 4), (4, 6)]:
            connection.execute(
                text(
                    "INSERT INTO messages (id, conversation_id, seq, author_user_id,"
                    " client_message_id, body, created_at)"
                    " VALUES (:id, :cid, :seq, 'user-a', :client, 'oi', :at)"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "cid": conversation_id,
                    "seq": seq,
                    "client": str(uuid.uuid4()),
                    "at": _at(minute),
                },
            )
        periods = [
            # (usuario, papel, entrada, saida)
            ("user-a", "owner", 0, None),  # desde o inicio, vigente
            ("user-b", "member", 3, None),  # entrou depois de mensagens antigas
            ("user-c", "member", 0, 5),  # periodo encerrado
            ("user-d", "member", 6.5, 7),  # periodo encerrado sem mensagens
            ("user-e", "member", 1, 1),  # saiu no mesmo instante da mensagem 1
        ]
        for user_id, role, joined, left in periods:
            connection.execute(
                text(
                    "INSERT INTO conversation_participants (id, conversation_id, user_id,"
                    " role, can_publish, joined_at, left_at, left_reason)"
                    " VALUES (:id, :cid, :user_id, :role, false, :joined, :left, :reason)"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "cid": conversation_id,
                    "user_id": user_id,
                    "role": role,
                    "joined": _at(joined),
                    "left": _at(left) if left is not None else None,
                    "reason": "left" if left is not None else None,
                },
            )
    return conversation_id


def _bounds(engine: Engine, conversation_id: str) -> dict[str, tuple[int, int | None]]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "SELECT user_id, joined_seq, left_seq FROM conversation_participants"
                " WHERE conversation_id = :cid"
            ),
            {"cid": conversation_id},
        ).all()
    return {row.user_id: (row.joined_seq, row.left_seq) for row in rows}


EXPECTED = {
    "user-a": (0, None),
    "user-b": (2, None),
    "user-c": (0, 3),
    "user-d": (4, 4),
    "user-e": (0, 1),
}


def test_preenche_os_limites_e_desce_e_sobe_de_novo(at_chat002: Engine) -> None:
    conversation_id = _seed(at_chat002)

    _alembic("upgrade", TARGET)
    assert _bounds(at_chat002, conversation_id) == EXPECTED

    _alembic("downgrade", BEFORE)
    columns = {c["name"] for c in inspect(at_chat002).get_columns("conversation_participants")}
    assert {"joined_seq", "left_seq"}.isdisjoint(columns)
    history = {c["name"] for c in inspect(at_chat002).get_columns("conversation_history")}
    assert "target_property_id" not in history
    indexes = {i["name"] for i in inspect(at_chat002).get_indexes("messages")}
    assert "ix_messages_created_at" not in indexes

    _alembic("upgrade", TARGET)
    assert _bounds(at_chat002, conversation_id) == EXPECTED
    indexes = {i["name"] for i in inspect(at_chat002).get_indexes("messages")}
    assert "ix_messages_created_at" in indexes


def test_restricoes_novas_valem_no_banco(at_chat002: Engine) -> None:
    conversation_id = _seed(at_chat002)
    _alembic("upgrade", TARGET)

    with pytest.raises(Exception), at_chat002.begin() as connection:  # noqa: B017
        # Periodo encerrado sem `left_seq`.
        connection.execute(
            text(
                "UPDATE conversation_participants SET left_seq = NULL"
                " WHERE conversation_id = :cid AND user_id = 'user-c'"
            ),
            {"cid": conversation_id},
        )
    with pytest.raises(Exception), at_chat002.begin() as connection:  # noqa: B017
        # Saida antes da entrada.
        connection.execute(
            text(
                "UPDATE conversation_participants SET left_seq = 0"
                " WHERE conversation_id = :cid AND user_id = 'user-b'"
            ),
            {"cid": conversation_id},
        )
    with pytest.raises(Exception), at_chat002.begin() as connection:  # noqa: B017
        # Aviso de propriedade inativada fora do canal de propriedade.
        connection.execute(
            text("UPDATE conversations SET property_inactivated_at = now() WHERE id = :cid"),
            {"cid": conversation_id},
        )
    with pytest.raises(Exception), at_chat002.begin() as connection:  # noqa: B017
        # Propriedade de destino fora da saida por transferencia.
        connection.execute(
            text(
                "INSERT INTO conversation_history (id, conversation_id, action,"
                " subject_user_id, occurred_at, target_property_id)"
                " VALUES (:id, :cid, 'participantJoined', 'user-b', now(), 'prop-2')"
            ),
            {"id": str(uuid.uuid4()), "cid": conversation_id},
        )
    with at_chat002.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO conversation_history (id, conversation_id, action, occurred_at)"
                " VALUES (:id, :cid, 'propertyInactivated', now())"
            ),
            {"id": str(uuid.uuid4()), "cid": conversation_id},
        )
