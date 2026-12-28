"""`applyUserPropertyManagerChange` contra um PostgreSQL de verdade (SPEC-013, T047).

O efeito e aplicado numa transacao, a versao das propriedades e incrementada, a chave fica
em `property_manager_changes`, e a repeticao com a mesma chave nao aplica de novo.

SPEC-009 (T047, research D3): a saida do usuario das listas de responsaveis do setor vai
na mesma transacao; se uma lista mudou desde a leitura, nada e gravado.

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
from history_support import history_recorder
from sqlalchemy import text
from sqlalchemy.engine import Engine

from org_api.application.errors import DependencyUnavailableError
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.user_manager_change_service import UserManagerChangeService
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import SectorManager
from org_api.domain.user_manager_change import UserManagerChange, UserManagerChangeKind
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresPropertyManagerChangeRepository,
    PostgresPropertyRepository,
    PostgresPropertySectorManagerRepository,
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
    properties.save(_prop("p1", "11111111000111", ("user-c", True)), NO_HISTORY)
    properties.save(_prop("p2", "22222222000122", (A, True), (B, False)), NO_HISTORY)
    service = UserManagerChangeService(
        properties=properties,
        changes=PostgresPropertyManagerChangeRepository(factory),
        audit_trail=InMemoryAuditTrail(),
        history_recorder=history_recorder(),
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


def _sector_service(
    banco: Engine,
) -> tuple[UserManagerChangeService, PostgresPropertyRepository, PostgresPropertySectorManagerRepository]:
    factory = create_session_factory(banco)
    properties = PostgresPropertyRepository(factory)
    properties.save(_prop("p1", "11111111000111", ("user-c", True)), NO_HISTORY)
    properties.save(_prop("p2", "22222222000122", (A, True), (B, False)), NO_HISTORY)
    # A lista do setor aponta para um setor cadastrado (chave estrangeira em `sectors`).
    with banco.begin() as connection:
        connection.execute(
            text(
                "insert into sectors"
                " (id, code, name, normalized_name, type, status, created_at, updated_at,"
                " version)"
                " values ('s-1', 'SET-s-1', 's-1', 's-1', 'operational', 'active', now(), now(), 1)"
            )
        )
        # A troca confere de novo o setor no tipo da propriedade (revisao do QA no #145).
        connection.execute(
            text(
                "insert into property_type_sector_versions (property_type, version)"
                " values ('hotel', 1) on conflict do nothing"
            )
        )
        connection.execute(
            text(
                "insert into property_type_sectors (property_type, sector_id, position)"
                " values ('hotel', 's-1', 0)"
            )
        )
    sector_managers = PostgresPropertySectorManagerRepository(factory)
    sector_managers.replace(
        "p2",
        "s-1",
        (
            SectorManager(B, True, 0, NOW, "admin-antigo"),
            SectorManager("user-d", False, 1, NOW, "admin-antigo"),
        ),
        expected_version=1, history=NO_HISTORY,
    )
    service = UserManagerChangeService(
        properties=properties,
        changes=PostgresPropertyManagerChangeRepository(factory),
        audit_trail=InMemoryAuditTrail(),
        history_recorder=history_recorder(),
        clock=lambda: NOW,
        sector_managers=sector_managers,
    )
    return service, properties, sector_managers


def test_ApplyGravaAsListasDoSetorNaMesmaTransacao(banco: Engine) -> None:
    service, properties, sector_managers = _sector_service(banco)

    result = service.apply("transfer-1", _transfer())

    stored = sector_managers.get("p2", "s-1")
    assert [(m.user_id, m.primary) for m in stored.managers] == [("user-d", True)]
    assert stored.version == 3
    assert [(e.sector_id, e.new_primary_user_id) for e in result.sector_effects] == [
        ("s-1", "user-d")
    ]
    assert sector_managers.lists_of_user(B) == ()
    # A propriedade e a lista foram gravadas juntas.
    assert [m.user_id for m in properties.get_by_id("p2").data.managers] == [A]  # type: ignore[union-attr]
    with banco.connect() as connection:
        row = connection.execute(text("select result from property_manager_changes")).one()
    assert row.result["sectorEffects"] == [
        {"propertyId": "p2", "sectorId": "s-1", "change": "ended", "newPrimaryUserId": "user-d"}
    ]


def test_ListaQueMudouDesdeALeituraNaoGravaNada(
    banco: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    service, properties, sector_managers = _sector_service(banco)
    original = sector_managers.lists_of_user

    def stale(user_id: str):  # type: ignore[no-untyped-def]
        lists = original(user_id)
        # Outra troca grava a lista depois da leitura.
        current = sector_managers.get("p2", "s-1")
        sector_managers.replace("p2", "s-1", current.managers, expected_version=current.version, history=NO_HISTORY)
        return lists

    monkeypatch.setattr(sector_managers, "lists_of_user", stale)

    with pytest.raises(DependencyUnavailableError):
        service.apply("transfer-1", _transfer())

    assert properties.get_by_id("p2").version == 1  # type: ignore[union-attr]
    assert sector_managers.get("p2", "s-1").version == 3
    assert [m.user_id for m in sector_managers.get("p2", "s-1").managers] == [B, "user-d"]
    with banco.connect() as connection:
        assert connection.scalar(text("select count(*) from property_manager_changes")) == 0
