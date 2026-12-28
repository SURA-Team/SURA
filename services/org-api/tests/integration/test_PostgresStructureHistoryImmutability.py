"""O item do historico nao muda nem some, num PostgreSQL de verdade (SPEC-012, T017).

Cenario 1.7 (SC-004, FR-003; ADR-058, itens 2 e 3): `UPDATE`, `DELETE` e `TRUNCATE` com o
papel da aplicacao sao recusados pelo privilegio revogado e, se o dono da tabela devolver o
privilegio a si, pelos gatilhos.

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError
from structure_write_support import SEEDED_ENTRY_ID, seed_structure

from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
TABLE = "structure_history_entries"
CHANGES = {
    "UPDATE": f"UPDATE {TABLE} SET actor_name = 'Outra pessoa'",
    "DELETE": f"DELETE FROM {TABLE}",
    "TRUNCATE": f"TRUNCATE {TABLE}",
}
# SQLSTATE: privilegio insuficiente e excecao lancada pelo gatilho.
INSUFFICIENT_PRIVILEGE, RAISED_BY_TRIGGER = "42501", "P0001"

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        seed_structure(create_session_factory(engine))
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _rows(engine: Engine) -> list[tuple[object, ...]]:
    with engine.connect() as connection:
        return [tuple(row) for row in connection.execute(text(f"SELECT * FROM {TABLE}"))]


def _refused_with(engine: Engine, statement: str) -> str | None:
    with pytest.raises(DBAPIError) as refusal, engine.begin() as connection:
        connection.execute(text(statement))

    return getattr(refusal.value.orig, "sqlstate", None)


def test_OPapelDaAplicacaoSoLeEInsere(banco: Engine) -> None:
    with banco.connect() as connection:
        granted = {
            privilege: connection.scalar(
                text("SELECT has_table_privilege(current_user, :table, :privilege)"),
                {"table": TABLE, "privilege": privilege},
            )
            for privilege in ("SELECT", "INSERT", *CHANGES)
        }

    assert granted == {
        "SELECT": True,
        "INSERT": True,
        "UPDATE": False,
        "DELETE": False,
        "TRUNCATE": False,
    }


@pytest.mark.parametrize("operation", CHANGES)
def test_AlteracaoEExclusaoSaoRecusadasMesmoComOPrivilegioDevolvido(
    banco: Engine, operation: str
) -> None:
    before = _rows(banco)
    assert [row for row in before if SEEDED_ENTRY_ID in row] == before != []

    assert _refused_with(banco, CHANGES[operation]) == INSUFFICIENT_PRIVILEGE

    with banco.begin() as connection:
        connection.execute(text(f"GRANT {operation} ON {TABLE} TO CURRENT_USER"))
    # Com o privilegio de volta, quem recusa e o gatilho.
    assert _refused_with(banco, CHANGES[operation]) == RAISED_BY_TRIGGER
    assert _rows(banco) == before
