"""Migracao da situacao "Em implantacao" para Ativa contra um PostgreSQL de verdade
(SPEC-005, historia 1, cenario 3; ADR-037, item 5).

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from org_api.domain.audit import AuditAction, AuditEvent
from org_api.infrastructure.audit import structured_log_audit_trail
from org_api.infrastructure.database import create_database_engine

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
STATUS_MIGRATION_PARENT = "20261023_user017b"

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def eventos(monkeypatch: pytest.MonkeyPatch) -> list[AuditEvent]:
    # O `fileConfig` do Alembic desliga os loggers existentes; volta como estava no fim.
    audit_logger = logging.getLogger(structured_log_audit_trail.AUDIT_LOGGER_NAME)
    monkeypatch.setattr(audit_logger, "disabled", audit_logger.disabled)
    recorded: list[AuditEvent] = []
    monkeypatch.setattr(
        structured_log_audit_trail.StructuredLogAuditTrail,
        "record",
        lambda self, event: recorded.append(event),
    )
    return recorded


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[object]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), STATUS_MIGRATION_PARENT)
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _insert(engine, property_id: str, document: str, code: str, status: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO properties (id, code, name, normalized_name, document, type,"
                " status, state_code, city, zip_code, address_line, version, created_at,"
                " updated_at) VALUES (:id, :code, 'Hotel', 'hotel', :document, 'hotel',"
                " :status, 'PR', 'Curitiba', '80000100', 'Rua A, 1', 2,"
                " '2026-10-01 10:00:00+00', '2026-10-01 10:00:00+00')"
            ),
            {"id": property_id, "code": code, "document": document, "status": status},
        )


def test_UmEventoPorPropriedadeMigradaENenhumNaSegundaExecucao(
    banco, eventos: list[AuditEvent]
) -> None:
    _insert(banco, "p-1", "11111111000111", "PRO-0001", "implementation")
    _insert(banco, "p-2", "22222222000122", "PRO-0002", "implementation")
    _insert(banco, "p-3", "33333333000133", "PRO-0003", "active")

    command.upgrade(_alembic(), "head")

    with banco.connect() as connection:
        rows = dict(
            connection.execute(text("SELECT id, status || ':' || version FROM properties")).all()
        )
    assert rows == {"p-1": "active:3", "p-2": "active:3", "p-3": "active:2"}
    assert sorted(event.resource_id for event in eventos) == ["p-1", "p-2"]
    for event in eventos:
        assert event.action is AuditAction.PROPERTY_UPDATED
        assert event.resource_type == "property"
        assert event.user_id is None
        assert event.metadata["origin"] == "ADR-037"
        assert event.metadata["changes"] == {
            "status": {"from": "implementation", "to": "active"}
        }

    command.downgrade(_alembic(), STATUS_MIGRATION_PARENT)
    command.upgrade(_alembic(), "head")

    assert len(eventos) == 2
