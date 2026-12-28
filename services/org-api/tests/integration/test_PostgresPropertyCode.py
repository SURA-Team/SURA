"""Codigo da propriedade e migration contra um PostgreSQL de verdade (TASK-ORG-014).

O SQLite dos testes unitarios nao tem SEQUENCE. Estes testes rodam so quando
ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel, por exemplo:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from sqlalchemy import text

from org_api.application.property_service import PropertyService
from org_api.domain.permissions import PROPERTIES_CREATE, GrantedPermission, Principal
from org_api.domain.property import PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    PROPERTY_CODE_SEQUENCE_NAME,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresCodeSequence,
    PostgresPropertyRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

ADMIN = Principal(user_id="user-1", permissions=(GrantedPermission(PROPERTIES_CREATE),))


class _NoCollaborators:
    def count_active_collaborators(self, property_ids):  # type: ignore[no-untyped-def]
        return {property_id: 0 for property_id in property_ids}


class _NoPhotos:
    def resolve_read_url(self, file_id: str) -> None:
        return None

    def link(self, file_id: str, property_id: str) -> None:
        return None

    def unlink(self, file_id: str, property_id: str) -> None:
        return None


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[object]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _service(engine) -> PropertyService:
    session_factory = create_session_factory(engine)

    return PropertyService(
        repository=PostgresPropertyRepository(session_factory),
        code_sequence=PostgresCodeSequence(session_factory, PROPERTY_CODE_SEQUENCE_NAME),
        collaborator_counter=_NoCollaborators(),
        audit_trail=InMemoryAuditTrail(),
        history_recorder=history_recorder(),
        photo_url_resolver=_NoPhotos(),
        photo_file_links=_NoPhotos(),
        cancellations=build_cancellations(),
    )


def _data(document: str) -> PropertyData:
    return PropertyData(
        name=f"Hotel {document}",
        document=document,
        type=PropertyType.HOTEL,
        status=PropertyStatus.ACTIVE,
        state_code="PR",
        city="Curitiba",
        zip_code="80000100",
        address_line="Rua A, 1",
        managers=(PropertyManagerAssignment("user-10", primary=True),),
    )


def test_MigrationNumeraAsExistentesEOCadastroContinuaASequencia(banco) -> None:
    command.downgrade(_alembic(), "20261015_org011a")
    with banco.begin() as connection:
        for property_id, document, created_at in [
            ("p-b", "22222222000122", "2026-10-02 10:00:00+00"),
            ("p-a", "11111111000111", "2026-10-01 10:00:00+00"),
        ]:
            connection.execute(
                text(
                    "INSERT INTO properties (id, name, normalized_name, document, type, status,"
                    " state_code, city, zip_code, address_line, version, created_at, updated_at)"
                    " VALUES (:id, 'Hotel', 'hotel', :document, 'hotel', 'active', 'PR',"
                    " 'Curitiba', '80000100', 'Rua A, 1', 1, :created_at, :created_at)"
                ),
                {"id": property_id, "document": document, "created_at": created_at},
            )
    command.upgrade(_alembic(), "head")

    created = _service(banco).create(ADMIN, _data("33333333000133"))

    with banco.connect() as connection:
        codes = dict(connection.execute(text("SELECT id, code FROM properties")).all())

    assert codes["p-a"] == "PRO-0001"
    assert codes["p-b"] == "PRO-0002"
    assert created.property.code == "PRO-0003"


def test_CadastrosSimultaneosNuncaRepetemOCodigo(banco) -> None:
    service = _service(banco)
    documents = [f"{number:014d}" for number in range(1, 21)]

    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(lambda document: service.create(ADMIN, _data(document)).property.code, documents))

    assert len(set(codes)) == 20


def test_DowngradeRemoveAColunaEASequence(banco) -> None:
    command.downgrade(_alembic(), "20261015_org011a")

    with banco.connect() as connection:
        sequence = connection.scalar(
            text("select count(*) from pg_class where relname = :name and relkind = 'S'"),
            {"name": PROPERTY_CODE_SEQUENCE_NAME},
        )
        column = connection.scalar(
            text(
                "select count(*) from information_schema.columns"
                " where table_name = 'properties' and column_name = 'code'"
            )
        )

    assert sequence == 0
    assert column == 0
    command.upgrade(_alembic(), "head")
