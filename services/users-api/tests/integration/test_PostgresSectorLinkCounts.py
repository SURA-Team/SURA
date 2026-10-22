"""Contagem por setor e cargos por propriedade contra um PostgreSQL de verdade (TASK-USER-012).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes unitarios.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

from users_api.infrastructure.database import (
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

# (id, situacao, propriedade, setor, cargo)
USERS = [
    ("u-1", "active", "property-1", "sector-a", "job-title-b"),
    ("u-2", "blocked", "property-1", "sector-a", "job-title-B"),
    ("u-3", "registration_pending", "property-1", "sector-a", "job-title-a"),
    ("u-4", "active", "property-1", "sector-a", "job-title-a"),
    ("u-5", "invited", "property-1", "sector-a", "job-title-z"),
    ("u-6", "invitation_expired", "property-2", "sector-a", "job-title-z"),
    ("u-7", "invitation_cancelled", "property-2", "sector-b", "job-title-z"),
    ("u-8", "inactive", "property-2", "sector-b", "job-title-z"),
]


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def repository(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresUserLinkRepository]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    factory = create_session_factory(engine)
    with factory.begin() as session:
        for user_id, status, *_ in USERS:
            session.add(UserModel(id=user_id, email=f"{user_id}@exemplo.com", status=status))
        session.flush()
        for user_id, _, property_id, sector_id, job_title_id in USERS:
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id=job_title_id,
                )
            )
    try:
        yield PostgresUserLinkRepository(factory)
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def test_CA1_CA2_ContagemPorSetorEPropriedadeNoPostgres(repository) -> None:
    counts = repository.count_by_sectors_and_properties(
        ["sector-a", "sector-b", "sector-x"], ["property-1", "property-2", "property-x"]
    )

    # Par sem colaborador nem convite pendente nao aparece; a aplicacao completa com zero.
    assert counts == {
        ("sector-a", "property-1"): (4, 1),
        ("sector-a", "property-2"): (0, 1),
    }


def test_CA9_CA10_CargosDistintosEmOrdemCrescenteNoPostgres(repository) -> None:
    job_titles = repository.job_titles_by_properties(["property-1", "property-2", "x"])

    # Ordem por ponto de codigo, independente da collation do banco.
    assert job_titles == {"property-1": ("job-title-B", "job-title-a", "job-title-b")}
