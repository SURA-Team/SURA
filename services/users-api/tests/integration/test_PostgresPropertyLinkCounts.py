"""`countPropertyUserLinks` contra um PostgreSQL de verdade (SPEC-010, FR-010).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic.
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
    ("u-1", "active", "property-1", "sector-a", "job-title-a"),
    ("u-2", "blocked", "property-1", "sector-a", "job-title-b"),
    ("u-3", "registration_pending", "property-2", "sector-a", "job-title-a"),
    ("u-4", "invited", "property-1", "sector-a", "job-title-a"),
    ("u-5", "invitation_expired", "property-1", "sector-b", "job-title-a"),
    ("u-6", "invited", "property-3", "sector-b", "job-title-b"),
    ("u-7", "invitation_cancelled", "property-1", "sector-a", "job-title-a"),
    ("u-8", "inactive", "property-1", "sector-a", "job-title-a"),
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


def test_ColaboradoresEConvitesPendentesPorPropriedade(
    repository: PostgresUserLinkRepository,
) -> None:
    counts = repository.count_by_properties(
        ["property-1", "property-2", "property-3", "property-x"]
    )

    # Sem convite, sem colaborador e desconhecida contam zero; cancelado e inativo nao contam.
    assert counts == {
        "property-1": (2, 2),
        "property-2": (1, 0),
        "property-3": (0, 1),
        "property-x": (0, 0),
    }
    assert counts["property-1"][0] == repository.list_by_property("property-1", 0, 20).total_items
