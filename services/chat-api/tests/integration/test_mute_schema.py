"""Restrições de `conversation_mutes` (SPEC-028, T003; modelo de dados; pesquisa R1).

Um silêncio por período de participação; `duration` só com os valores do contrato;
`muted_until` nulo só em `always`; o período apagado leva o silêncio. Roda com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from chat_database import requires_postgres
from chat_realtime import create_group
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

pytestmark = requires_postgres

T0 = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def _participant_id(engine: Engine, conversation_id: str, user_id: str) -> uuid.UUID:
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT id FROM conversation_participants"
                " WHERE conversation_id = :c AND user_id = :u AND left_at IS NULL"
            ),
            {"c": conversation_id, "u": user_id},
        ).scalar_one()


def _insert(engine: Engine, participant_id: object, duration: str, until: datetime | None) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO conversation_mutes (participant_id, duration, muted_until, muted_at)"
                " VALUES (:p, :d, :u, :a)"
            ),
            {"p": participant_id, "d": duration, "u": until, "a": T0},
        )


@pytest.fixture
def participant(clean_engine: Engine) -> uuid.UUID:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    return _participant_id(clean_engine, conversation_id, "u-1")


def test_aceita_os_tres_periodos(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    _insert(
        clean_engine,
        _participant_id(clean_engine, conversation_id, "u-1"),
        "eightHours",
        T0 + timedelta(hours=8),
    )
    _insert(
        clean_engine,
        _participant_id(clean_engine, conversation_id, "u-2"),
        "oneWeek",
        T0 + timedelta(days=7),
    )
    _insert(clean_engine, _participant_id(clean_engine, conversation_id, "u-3"), "always", None)

    with clean_engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM conversation_mutes")).scalar_one() == 3


@pytest.mark.parametrize(
    ("duration", "until"),
    [
        ("twoHours", T0 + timedelta(hours=2)),
        ("always", T0 + timedelta(hours=8)),
        ("eightHours", None),
        ("oneWeek", T0 - timedelta(hours=1)),
    ],
)
def test_recusa_periodo_ou_prazo_invalido(
    clean_engine: Engine, participant: uuid.UUID, duration: str, until: datetime | None
) -> None:
    with pytest.raises(IntegrityError):
        _insert(clean_engine, participant, duration, until)


def test_um_silencio_por_periodo(clean_engine: Engine, participant: uuid.UUID) -> None:
    _insert(clean_engine, participant, "always", None)

    with pytest.raises(IntegrityError):
        _insert(clean_engine, participant, "eightHours", T0 + timedelta(hours=8))


def test_exige_periodo_existente(clean_engine: Engine) -> None:
    with pytest.raises(IntegrityError):
        _insert(clean_engine, uuid.uuid4(), "always", None)


def test_periodo_apagado_leva_o_silencio(clean_engine: Engine, participant: uuid.UUID) -> None:
    _insert(clean_engine, participant, "always", None)

    with clean_engine.begin() as connection:
        connection.execute(
            text("DELETE FROM conversation_participants WHERE id = :p"), {"p": participant}
        )
        remaining = connection.execute(text("SELECT count(*) FROM conversation_mutes")).scalar_one()

    assert remaining == 0
