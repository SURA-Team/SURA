"""Responsaveis da propriedade no repositorio contra um PostgreSQL de verdade
(SPEC-013, T014; research D2).

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from property_query_support import property_query
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

from org_api.application.errors import PropertyAlreadyExistsError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresPropertyRepository

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 4, 9, 0, tzinfo=UTC)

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


def _manager(user_id: str, primary: bool, started_at: datetime = NOW) -> PropertyManagerAssignment:
    return PropertyManagerAssignment(user_id=user_id, primary=primary, started_at=started_at)


def _property(property_id: str, document: str, *managers: PropertyManagerAssignment) -> Property:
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
            managers=managers,
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def test_GravaELeALista_PrincipalPrimeiroEAdicionaisPeloInicio(banco: Engine) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    prop = _property(
        "p-1",
        "11111111000111",
        _manager("user-10", True),
        _manager("user-30", False, LATER),
        _manager("user-20", False, NOW),
    )

    repository.save(prop, NO_HISTORY)

    stored = repository.get_by_id("p-1")
    assert stored is not None
    assert [(m.user_id, m.primary, m.started_at) for m in stored.data.managers] == [
        ("user-10", True, NOW),
        ("user-20", False, NOW),
        ("user-30", False, LATER),
    ]


def test_TrocaOPrincipalNumaSoTransacaoSemFerirOIndiceUnico(banco: Engine) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    prop = _property("p-1", "11111111000111", _manager("user-10", True), _manager("user-20", False))
    repository.save(prop, NO_HISTORY)

    swapped = (_manager("user-20", True), _manager("user-10", False))
    repository.save(prop.with_data(replace(prop.data, managers=swapped), updated_at=LATER), NO_HISTORY)

    stored = repository.get_by_id("p-1")
    assert stored is not None
    assert [(m.user_id, m.primary) for m in stored.data.managers] == [
        ("user-20", True),
        ("user-10", False),
    ]
    assert stored.version == 2


def test_CnpjRepetidoNaGravacaoViraPropriedadeJaCadastrada(banco: Engine) -> None:
    # O cadastro simultaneo do mesmo CNPJ passa pela consulta previa e para no indice.
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repository.save(_property("p-1", "11111111000111", _manager("user-10", True)), NO_HISTORY)

    with pytest.raises(PropertyAlreadyExistsError):
        repository.save(_property("p-2", "11111111000111", _manager("user-20", True)), NO_HISTORY)


def test_OutraViolacaoNaGravacaoNaoViraCnpjJaCadastrado(banco: Engine) -> None:
    # Revisao do QA no #150: a violacao de `property_managers` (aqui, o mesmo usuario duas
    # vezes na lista) sobe como erro, e nao como "CNPJ ja cadastrado".
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repeated = _property("p-1", "11111111000111", _manager("user-10", True), _manager("user-10", False))

    with pytest.raises(IntegrityError):
        repository.save(repeated, NO_HISTORY)
    assert repository.get_by_id("p-1") is None


def test_InativacaoApagaAsLinhas(banco: Engine) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    prop = _property("p-1", "11111111000111", _manager("user-10", True))
    repository.save(prop, NO_HISTORY)

    repository.save(prop.inactivate(updated_at=LATER), NO_HISTORY)

    with banco.connect() as connection:
        count = connection.scalar(text("select count(*) from property_managers"))
    assert count == 0
    assert repository.get_by_id("p-1").data.managers == ()  # type: ignore[union-attr]


def test_BuscaAsPropriedadesDeUmResponsavel(banco: Engine) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repository.save(_property("p-a", "11111111000111", _manager("user-r", False), _manager("user-1", True)), NO_HISTORY)
    repository.save(_property("p-b", "22222222000122", _manager("user-r", True)), NO_HISTORY)
    repository.save(_property("p-c", "33333333000133", _manager("user-2", True)), NO_HISTORY)

    found = repository.list_by_manager("user-r")

    assert [prop.property_id for prop in found] == ["p-a", "p-b"]
    assert [len(prop.data.managers) for prop in found] == [2, 1]


def test_ListagemTrazOsResponsaveisDeCadaPropriedade(banco: Engine) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repository.save(_property("p-a", "11111111000111", _manager("user-1", True)), NO_HISTORY)
    repository.save(
        _property("p-b", "22222222000122", _manager("user-2", True), _manager("user-3", False)), NO_HISTORY
    )

    page = repository.list_page(property_query())

    assert {prop.property_id: [m.user_id for m in prop.data.managers] for prop in page.items} == {
        "p-a": ["user-1"],
        "p-b": ["user-2", "user-3"],
    }
