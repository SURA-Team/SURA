"""`applyUserPropertyManagerChange` contra um PostgreSQL de verdade (SPEC-013, T047).

O efeito e aplicado numa transacao, a versao das propriedades e incrementada, a chave fica
em `property_manager_changes`, e a repeticao com a mesma chave nao aplica de novo.

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import Engine

from org_api.application.user_manager_change_service import UserManagerChangeService
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.user_manager_change import UserManagerChange, UserManagerChangeKind
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresPropertyManagerChangeRepository,
    PostgresPropertyRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
A, B = "user-a", "user-b"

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
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _prop(property_id: str, document: str, *managers: tuple[str, bool]) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=f"Hotel {property_id}",
            document=document,
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=tuple(PropertyManagerAssignment(u, p, NOW) for u, p in managers),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _service(banco: Engine) -> tuple[UserManagerChangeService, PostgresPropertyRepository]:
    factory = create_session_factory(banco)
    properties = PostgresPropertyRepository(factory)
    properties.save(_prop("p1", "11111111000111", ("user-c", True)))
    properties.save(_prop("p2", "22222222000122", (A, True), (B, False)))
    service = UserManagerChangeService(
        properties=properties,
        changes=PostgresPropertyManagerChangeRepository(factory),
        audit_trail=InMemoryAuditTrail(),
        clock=lambda: NOW,
    )
    return service, properties


def _transfer() -> UserManagerChange:
    return UserManagerChange(
        user_id=B,
        kind=UserManagerChangeKind.TRANSFER,
        requested_by="user-admin",
        origin_property_id="p2",
        destination_property_id="p1",
    )


def test_ApplyGravaAsPropriedadesEAChaveNumaTransacao(banco: Engine) -> None:
    service, properties = _service(banco)

    result = service.apply("transfer-1", _transfer())

    p1, p2 = properties.get_by_id("p1"), properties.get_by_id("p2")
    assert p1 is not None and p2 is not None
    assert [(m.user_id, m.primary) for m in p2.data.managers] == [(A, True)]
    assert [(m.user_id, m.primary) for m in p1.data.managers] == [("user-c", True), (B, False)]
    assert (p1.version, p2.version) == (2, 2)
    with banco.connect() as connection:
        row = connection.execute(
            text("select user_id, kind, result from property_manager_changes")
        ).one()
    assert (row.user_id, row.kind) == (B, "transfer")
    assert row.result == result.to_dict()


def test_RepeticaoComAMesmaChaveNaoAplicaDeNovo(banco: Engine) -> None:
    service, properties = _service(banco)
    first = service.apply("transfer-1", _transfer())

    second = service.apply("transfer-1", _transfer())

    assert second == first
    assert properties.get_by_id("p2").version == 2  # type: ignore[union-attr]
    with banco.connect() as connection:
        assert connection.scalar(text("select count(*) from property_manager_changes")) == 1


def test_ChamadasSimultaneasComAMesmaChaveAplicamUmaVez(banco: Engine) -> None:
    service, properties = _service(banco)
    barrier = Barrier(2)

    def call() -> dict:
        barrier.wait()
        return service.apply("transfer-1", _transfer()).to_dict()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: call(), range(2)))

    assert results[0] == results[1]
    assert properties.get_by_id("p2").version == 2  # type: ignore[union-attr]
    assert [m.user_id for m in properties.get_by_id("p1").data.managers] == ["user-c", B]  # type: ignore[union-attr]
