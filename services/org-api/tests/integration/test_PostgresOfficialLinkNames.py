"""Nomes do cargo e da propriedade do vinculo contra um PostgreSQL de verdade (SPEC-013,
research D10).

O resolvedor le as propriedades e os cargos em lote, uma consulta de cada, a partir dos
identificadores que o Servico de Usuarios devolve. Rodam so quando ORG_TEST_POSTGRES_URL
aponta para um banco vazio e descartavel:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.official_link_names import (
    OfficialLinkNameResolver,
    OfficialLinkNames,
)
from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresJobTitleRepository,
    PostgresPropertyRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


class Banco:
    def __init__(self, engine) -> None:  # type: ignore[no-untyped-def]
        factory = create_session_factory(engine)
        self.properties = PostgresPropertyRepository(factory)
        self.job_titles = PostgresJobTitleRepository(factory)
        self.selects: list[str] = []

        @event.listens_for(engine, "before_cursor_execute")
        def _count(conn, cursor, statement, *args):  # type: ignore[no-untyped-def]
            if statement.lstrip().upper().startswith("SELECT"):
                self.selects.append(statement)


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[Banco]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield Banco(engine)
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _property(number: int, name: str) -> Property:
    return Property(
        property_id=f"p-{number}",
        code=f"PRO-{number:04d}",
        data=PropertyData(
            name=name,
            document=f"1111111100011{number}",
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=(PropertyManagerAssignment("user-10", primary=True, started_at=NOW),),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _job_title(job_title_id: str, code: str, name: str) -> JobTitle:
    return JobTitle(
        job_title_id=job_title_id,
        code=code,
        data=JobTitleData(name=name),
        status=JobTitleStatus.ACTIVE,
        created_at=NOW,
        updated_at=NOW,
    )


def test_LeOsNomesEmLoteComUmaConsultaDeCada(banco: Banco) -> None:
    banco.properties.save(_property(1, "Hotel Batel"), NO_HISTORY)
    banco.properties.save(_property(2, "Hotel Centro").inactivate(NOW), NO_HISTORY)
    banco.job_titles.save(_job_title("jt-gerente", "CAR-0001", "Gerente de Hospedagem"), NO_HISTORY)
    banco.job_titles.save(_job_title("jt-recepcao", "CAR-0002", "Recepcionista"), NO_HISTORY)
    resolver = OfficialLinkNameResolver(banco.properties, banco.job_titles)
    banco.selects.clear()

    names = resolver.resolve(
        {
            "user-10": ("p-1", "jt-gerente"),
            "user-20": ("p-2", "jt-recepcao"),
            "user-30": ("p-1", "jt-apagado"),
            "user-40": ("p-apagada", "jt-apagado"),
        }
    )

    assert names == {
        "user-10": OfficialLinkNames("Gerente de Hospedagem", "Hotel Batel"),
        # A propriedade inativa continua com o nome.
        "user-20": OfficialLinkNames("Recepcionista", "Hotel Centro"),
        "user-30": OfficialLinkNames(link_property_name="Hotel Batel"),
    }
    property_selects = [sql for sql in banco.selects if "FROM properties" in sql]
    job_title_selects = [sql for sql in banco.selects if "FROM job_titles" in sql]
    assert len(property_selects) == 1
    assert len(job_title_selects) == 1
