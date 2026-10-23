"""Transferencia contra um PostgreSQL de verdade (TASK-USER-017).

Rodam so quando USERS_TEST_POSTGRES_URL aponta para um banco vazio e descartavel. O banco
e criado pelas migrations do Alembic, e nao pelo `create_all` dos testes unitarios.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import AuthorizationCacheUnavailableError
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.database import (
    RoleModel,
    UserModel,
    UserOfficialLinkHistoryModel,
    UserOfficialLinkModel,
    UserRoleModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_transfer_repository import (
    PostgresTransferRepository,
)

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 10, 23, 12, 0, tzinfo=UTC)
TARGET = OfficialLinkIds("property-2", "sector-kitchen", "jt-cozinheiro")

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="recepcao", name="Recepção", protected=False),
                RoleModel(code="cozinha", name="Cozinha", protected=False),
                UserModel(id="recep", email="recep@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add_all(
            [
                UserRoleModel(user_id="recep", role_code="admin"),
                UserRoleModel(user_id="recep", role_code="recepcao"),
                UserOfficialLinkModel(
                    user_id="recep",
                    property_id="property-1",
                    sector_id="sector-reception",
                    job_title_id="jt-recep",
                ),
            ]
        )

    try:
        yield factory
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _state(factory: sessionmaker[Session]) -> tuple:
    with factory() as session:
        link = session.get(UserOfficialLinkModel, "recep")
        roles = set(session.scalars(select(UserRoleModel.role_code).where(UserRoleModel.user_id == "recep")))
        history = list(session.scalars(select(UserOfficialLinkHistoryModel)))
        return (link.property_id, link.sector_id, link.job_title_id), roles, history


def test_GravaOVinculoNovoOHistoricoEOsPerfisMantendoOAdmin(factory: sessionmaker[Session]) -> None:
    repository = PostgresTransferRepository(factory)
    subject = repository.subject("recep")

    result = repository.transfer(
        subject, TARGET, frozenset({"admin", "cozinha"}), "admin-1", NOW, lambda _: None
    )

    link, roles, [previous] = _state(factory)
    assert link == ("property-2", "sector-kitchen", "jt-cozinheiro")
    assert roles == {"admin", "cozinha"}
    assert (previous.job_title_id, previous.ended_by, previous.ended_at) == ("jt-recep", "admin-1", NOW)
    assert result.roles_changed


def test_FalhaAntesDaConfirmacaoNaoAlteraNada(factory: sessionmaker[Session]) -> None:
    repository = PostgresTransferRepository(factory)
    subject = repository.subject("recep")

    def fail(_):
        raise AuthorizationCacheUnavailableError

    with pytest.raises(AuthorizationCacheUnavailableError):
        repository.transfer(subject, TARGET, frozenset({"admin", "cozinha"}), "admin-1", NOW, fail)

    link, roles, history = _state(factory)
    assert link == ("property-1", "sector-reception", "jt-recep")
    assert roles == {"admin", "recepcao"}
    assert history == []
