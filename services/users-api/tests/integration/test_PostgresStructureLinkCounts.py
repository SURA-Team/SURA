"""Contagem por alvo contra um PostgreSQL de verdade (SPEC-010, FR-011 e D4).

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

from users_api.domain.invitation_target import InvitationTarget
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


def test_PorSetorPorCargoEPorSetorECargo(repository: PostgresUserLinkRepository) -> None:
    counts = repository.count_by_targets(
        [
            InvitationTarget(sector_id="sector-a"),
            InvitationTarget(sector_id="sector-b"),
            InvitationTarget(job_title_id="job-title-a"),
            InvitationTarget(sector_id="sector-a", job_title_id="job-title-a"),
            InvitationTarget(sector_id="sector-b", property_ids=frozenset({"property-3"})),
            InvitationTarget(sector_id="sector-x"),
        ]
    )

    assert counts == [(3, 1), (0, 2), (2, 2), (2, 1), (0, 1), (0, 0)]


def test_SemAlvoNaoConsulta(repository: PostgresUserLinkRepository) -> None:
    assert repository.count_by_targets([]) == []


def test_OMesmoCriterioDaContagemPorSetorEPropriedade(
    repository: PostgresUserLinkRepository,
) -> None:
    pairs = repository.count_by_sectors_and_properties(
        ["sector-a"], ["property-1", "property-2", "property-3"]
    )
    [total] = repository.count_by_targets([InvitationTarget(sector_id="sector-a")])

    assert total == tuple(sum(values) for values in zip(*pairs.values(), strict=True))
