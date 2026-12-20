"""Codigo do setor e migration contra um PostgreSQL de verdade (TASK-ORG-019).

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

from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.application.sector_service import SectorService
from org_api.domain.permissions import SECTORS_CREATE, GrantedPermission, Principal
from org_api.domain.sector import SectorType
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    SECTOR_CODE_SEQUENCE_NAME,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresCodeSequence,
    PostgresPropertyRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
    PropertyTypeSectorLinkInspector,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

ADMIN = Principal(user_id="user-1", permissions=(GrantedPermission(SECTORS_CREATE),))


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


def _service(engine) -> SectorService:
    session_factory = create_session_factory(engine)
    type_sectors = PostgresPropertyTypeSectorRepository(session_factory)

    return SectorService(
        repository=PostgresSectorRepository(session_factory),
        audit_trail=InMemoryAuditTrail(),
        history_recorder=history_recorder(),
        link_inspector=PropertyTypeSectorLinkInspector(
            type_sectors, _SemVinculos(), PostgresSectorJobTitleRepository(session_factory)
        ),
        property_type_sectors=type_sectors,
        property_counter=PostgresPropertyRepository(session_factory),
        code_sequence=PostgresCodeSequence(session_factory, SECTOR_CODE_SEQUENCE_NAME),
        collaborator_counter=_SemColaboradores(),
        cancellations=build_cancellations(),
    )


def test_MigrationNumeraOsExistentesEOCadastroContinuaASequencia(banco) -> None:
    command.downgrade(_alembic(), "20261020_org010a")
    with banco.begin() as connection:
        for sector_id, created_at in [
            ("s-b", "2026-10-02 10:00:00+00"),
            ("s-a", "2026-10-01 10:00:00+00"),
        ]:
            connection.execute(
                text(
                    "INSERT INTO sectors (id, name, normalized_name, type, status, created_at,"
                    " updated_at, version)"
                    " VALUES (:id, :id, :id, 'operational', 'active', :created_at, :created_at, 1)"
                ),
                {"id": sector_id, "created_at": created_at},
            )
    command.upgrade(_alembic(), "head")

    created = _service(banco).create(ADMIN, "Recepção", SectorType.OPERATIONAL)

    with banco.connect() as connection:
        codes = dict(connection.execute(text("SELECT id, code FROM sectors")).all())

    assert codes["s-a"] == "SET-0001"
    assert codes["s-b"] == "SET-0002"
    assert created.sector.code == "SET-0003"


def test_CadastrosSimultaneosNuncaRepetemOCodigo(banco) -> None:
    service = _service(banco)
    names = [f"Setor {number:02d}" for number in range(1, 21)]

    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(
            pool.map(
                lambda name: service.create(ADMIN, name, SectorType.OPERATIONAL).sector.code,
                names,
            )
        )

    assert len(set(codes)) == 20


def test_BancoRecusaCodigoRepetido(banco) -> None:
    insert = text(
        "INSERT INTO sectors (id, code, name, normalized_name, type, status, created_at,"
        " updated_at, version)"
        " VALUES (:id, 'SET-0001', :id, :id, 'operational', 'active', now(), now(), 1)"
    )
    with banco.begin() as connection:
        connection.execute(insert, {"id": "s-1"})

    with pytest.raises(Exception, match="uq_sectors_code"), banco.begin() as connection:
        connection.execute(insert, {"id": "s-2"})


def test_DowngradeRemoveAColunaEASequence(banco) -> None:
    command.downgrade(_alembic(), "20261020_org010a")

    with banco.connect() as connection:
        sequence = connection.scalar(
            text("select count(*) from pg_class where relname = :name and relkind = 'S'"),
            {"name": SECTOR_CODE_SEQUENCE_NAME},
        )
        column = connection.scalar(
            text(
                "select count(*) from information_schema.columns"
                " where table_name = 'sectors' and column_name = 'code'"
            )
        )

    assert sequence == 0
    assert column == 0
    command.upgrade(_alembic(), "head")


class _SemVinculos:
    """Contagem por setor do Servico de Usuarios, sempre zerada (SPEC-010)."""

    def count_sector(self, sector_id):  # type: ignore[no-untyped-def]
        del sector_id
        return StructureLinkCount(0, 0)


class _SemColaboradores:
    """Contagem de colaboradores por setor sem o Servico de Usuarios (TASK-ORG-026)."""

    def count_by_sector(self, sector_ids):  # type: ignore[no-untyped-def]
        return dict.fromkeys(sector_ids, 0)
