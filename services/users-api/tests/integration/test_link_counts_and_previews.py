"""Contagens e previas da SPEC-011 contra um PostgreSQL de verdade (T006).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

from users_api.domain.scope import Reach
from users_api.domain.user import JobTitleLinkCount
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
# (id, nome, propriedade)
USERS = [("u-1", "Ana", "property-1"), ("u-2", "Bruno", "property-1"), ("u-3", "Carla", "property-2")]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


@pytest.fixture
def repository(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresUserLinkRepository]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    engine = create_database_engine(POSTGRES_URL or "")
    factory = create_session_factory(engine)

    with factory.begin() as session:
        for user_id, name, _ in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status="active",
                    first_name=name,
                )
            )
        session.flush()
        for user_id, _, property_id in USERS:
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id="sector-a",
                    job_title_id="job-a",
                )
            )

    try:
        yield PostgresUserLinkRepository(factory)
    finally:
        engine.dispose()
        command.downgrade(config, "base")


def test_counts_and_previews(repository: PostgresUserLinkRepository) -> None:
    everything = Reach.everything()

    assert repository.count_by_job_titles(["job-a"]) == {"job-a": JobTitleLinkCount(3, 2)}
    previews = repository.preview_by_properties(["property-1", "property-2"], 1, everything)
    assert {key: [user.name for user in users] for key, users in previews.items()} == {
        "property-1": ["Ana"],
        "property-2": ["Carla"],
    }
    assert [user.name for user in repository.preview_by_job_title("job-a", 2, everything)] == [
        "Ana",
        "Bruno",
    ]
