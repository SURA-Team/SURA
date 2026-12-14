"""Migracao do responsavel unico para a lista de responsaveis contra um PostgreSQL de
verdade (SPEC-013, T011; ADR-040 e data-model.md, "Migracao").

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

from org_api.infrastructure.database import create_database_engine

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
# Migracao imediatamente anterior: a `20261202_org052a` (SPEC-005) ja passou a Ativa as
# propriedades em `implementation`, entao nao ha mais nenhuma para copiar.
BEFORE = "20261202_org052a"
SPEC013 = "20261127_spec013a"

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
    command.upgrade(_alembic(), BEFORE)
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _insert_property(engine: Engine, property_id: str, status: str, manager_id: str | None) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "insert into properties (id, code, name, normalized_name, document, type, status,"
                " state_code, city, zip_code, address_line, manager_id, version, created_at,"
                " updated_at) values (:id, :code, 'Hotel', 'hotel', :document, 'hotel', :status,"
                " 'PR', 'Curitiba', '80000100', 'Rua A, 1', :manager_id, 1,"
                " '2026-10-01 10:00:00+00', '2026-11-20 10:00:00+00')"
            ),
            {
                "id": property_id,
                "code": f"C-{property_id[-10:]}",
                "document": property_id.rjust(14, "0")[-14:],
                "status": status,
                "manager_id": manager_id,
            },
        )


def test_PropriedadeAtivaViraUmaLinhaPrincipalEInativaFicaSemLinhas(banco: Engine) -> None:
    _insert_property(banco, "p-ativa", "active", "user-10")
    _insert_property(banco, "p-inativa", "inactive", "user-30")
    _insert_property(banco, "p-sem", "active", None)

    command.upgrade(_alembic(), SPEC013)

    with banco.connect() as connection:
        rows = connection.execute(
            text(
                "select property_id, user_id, is_primary, started_at from property_managers"
                " order by property_id"
            )
        ).all()
        columns = {column["name"] for column in inspect(banco).get_columns("properties")}

    assert [(row.property_id, row.user_id, row.is_primary) for row in rows] == [
        ("p-ativa", "user-10", True),
    ]
    # O inicio da responsabilidade migrada e o `updated_at` da propriedade.
    # Compara o instante, e nao o texto: o fuso da sessao depende do servidor.
    assert {row.started_at for row in rows} == {datetime(2026, 11, 20, 10, tzinfo=UTC)}
    assert "manager_id" not in columns


def test_IndiceUnicoParcialImpedeDoisPrincipais(banco: Engine) -> None:
    _insert_property(banco, "p-ativa", "active", "user-10")
    command.upgrade(_alembic(), SPEC013)

    with pytest.raises(IntegrityError), banco.begin() as connection:
        connection.execute(
            text(
                "insert into property_managers (property_id, user_id, is_primary, started_at)"
                " values ('p-ativa', 'user-20', true, now())"
            )
        )

    with banco.begin() as connection:
        connection.execute(
            text(
                "insert into property_managers (property_id, user_id, is_primary, started_at)"
                " values ('p-ativa', 'user-20', false, now())"
            )
        )


def test_DowngradeRecriaAColunaComOPrincipal(banco: Engine) -> None:
    _insert_property(banco, "p-ativa", "active", "user-10")
    _insert_property(banco, "p-inativa", "inactive", "user-30")
    command.upgrade(_alembic(), SPEC013)
    with banco.begin() as connection:
        # Um adicional, que se perde no downgrade (data-model.md, "Migracao").
        connection.execute(
            text(
                "insert into property_managers (property_id, user_id, is_primary, started_at)"
                " values ('p-ativa', 'user-20', false, now())"
            )
        )

    command.downgrade(_alembic(), BEFORE)

    with banco.connect() as connection:
        managers = dict(connection.execute(text("select id, manager_id from properties")).all())
        tables = set(inspect(banco).get_table_names())

    assert managers == {"p-ativa": "user-10", "p-inativa": None}
    assert {"property_managers", "property_manager_changes"}.isdisjoint(tables)
