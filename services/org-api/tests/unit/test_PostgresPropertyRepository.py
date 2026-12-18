"""Repositorio SQL de propriedades, exercitado em SQLite em memoria."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from property_query_support import property_query
from sqlalchemy.pool import StaticPool

from org_api.application.errors import PropertyAlreadyExistsError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.database import (
    Base,
    PropertyModel,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresPropertyRepository

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _repository() -> PostgresPropertyRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresPropertyRepository(create_session_factory(engine))


def _property(
    property_id: str,
    name: str,
    document: str,
    status: PropertyStatus = PropertyStatus.ACTIVE,
) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=name,
            document=document,
            type=PropertyType.HOTEL,
            status=status,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=(PropertyManagerAssignment("user-10", primary=True, started_at=NOW),),
            email="contato@exemplo.com",
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def test_PropertyModelMapeiaDominioParaModeloEModeloParaDominio() -> None:
    prop = _property("p-1", "Hotel A", "11111111000111")

    assert PropertyModel.create(prop).to_domain(prop.data.managers) == prop


def test_SaveEGetByIdPersistemAPropriedade() -> None:
    repository = _repository()
    prop = _property("p-1", "Hotel A", "11111111000111")

    repository.save(prop, NO_HISTORY)

    assert repository.get_by_id("p-1") == prop
    assert repository.get_by_id("p-2") is None


def test_SaveDePropriedadeExistenteAtualizaOsDados() -> None:
    repository = _repository()
    prop = _property("p-1", "Hotel A", "11111111000111")
    repository.save(prop, NO_HISTORY)

    updated = prop.with_data(replace(prop.data, city="Londrina"), updated_at=NOW)
    repository.save(updated, NO_HISTORY)

    assert repository.get_by_id("p-1") == updated


def test_GetByDocumentEncontraPeloCnpj() -> None:
    repository = _repository()
    prop = _property("p-1", "Hotel A", "11111111000111")
    repository.save(prop, NO_HISTORY)

    assert repository.get_by_document("11111111000111") == prop
    assert repository.get_by_document("22222222000122") is None


def test_SaveComCnpjRepetidoLancaPropertyAlreadyExists() -> None:
    repository = _repository()
    repository.save(_property("p-1", "Hotel A", "11111111000111"), NO_HISTORY)

    with pytest.raises(PropertyAlreadyExistsError):
        repository.save(_property("p-2", "Hotel B", "11111111000111"), NO_HISTORY)


def test_ListPageOmiteInativasEOrdenaPorNome() -> None:
    repository = _repository()
    repository.save(_property("p-1", "Hotel C", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-2", "Hotel A", "22222222000122", PropertyStatus.INACTIVE), NO_HISTORY)
    repository.save(_property("p-3", "hotel b", "33333333000133", PropertyStatus.ACTIVE), NO_HISTORY)

    page = repository.list_page(property_query())

    assert [prop.property_id for prop in page.items] == ["p-3", "p-1"]
    assert page.total_items == 2


def test_ListSelectableOmiteInativas() -> None:
    repository = _repository()
    repository.save(_property("p-1", "Hotel A", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-2", "Hotel B", "22222222000122", PropertyStatus.INACTIVE), NO_HISTORY)

    assert [prop.property_id for prop in repository.list_selectable()] == ["p-1"]


def test_ModeloGuardaAVersaoDaPropriedade() -> None:
    prop = _property("p-1", "Hotel A", "11111111000111")
    edited = prop.with_data(replace(prop.data, city="Londrina"))

    assert PropertyModel.create(edited).to_domain().version == 2


def test_SaveAceitaAVersaoSeguinteEAtualizaAGravada() -> None:
    repository = _repository()
    prop = _property("p-1", "Hotel A", "11111111000111")
    repository.save(prop, NO_HISTORY)

    repository.save(prop.with_data(replace(prop.data, city="Londrina")), NO_HISTORY)

    assert repository.get_by_id("p-1").version == 2


def test_SaveRecusaEscritaAPartirDeVersaoDesatualizada() -> None:
    from org_api.application.errors import PreconditionFailedError

    repository = _repository()
    prop = _property("p-1", "Hotel A", "11111111000111")
    repository.save(prop, NO_HISTORY)
    repository.save(prop.with_data(replace(prop.data, city="Londrina")), NO_HISTORY)  # versao 2

    with pytest.raises(PreconditionFailedError):
        repository.save(prop.with_data(replace(prop.data, city="Maringa")), NO_HISTORY)  # tambem a partir da 1

    stored = repository.get_by_id("p-1")
    assert (stored.version, stored.data.city) == (2, "Londrina")


def test_CountByTypeContaSoAsAtivasDeCadaTipo() -> None:
    """TASK-ORG-015: base do `propertiesCount` do setor (ADR-017)."""

    repository = _repository()
    repository.save(_property("p1", "Hotel A", "11111111000101"), NO_HISTORY)
    repository.save(_property("p2", "Hotel B", "11111111000102", PropertyStatus.ACTIVE), NO_HISTORY)
    repository.save(_property("p3", "Hotel C", "11111111000103", PropertyStatus.INACTIVE), NO_HISTORY)
    sede = _property("p4", "Sede", "11111111000104")
    repository.save(replace(sede, data=replace(sede.data, type=PropertyType.HEADQUARTERS)), NO_HISTORY)

    assert repository.count_by_type() == {PropertyType.HOTEL: 2, PropertyType.HEADQUARTERS: 1}


def test_CountByTypeSemPropriedadesDevolveZeroParaCadaTipo() -> None:
    assert _repository().count_by_type() == {PropertyType.HOTEL: 0, PropertyType.HEADQUARTERS: 0}


def test_ListByTypeTrazTodasAsPropriedadesDoTipoInclusiveInativasPorNome() -> None:
    """Base da retirada de setor do tipo (TASK-USER-012)."""

    repository = _repository()
    repository.save(_property("p-b", "Hotel B", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-a", "Hotel A", "22222222000122", PropertyStatus.INACTIVE), NO_HISTORY)
    sede = _property("p-sede", "Sede", "33333333000133")
    repository.save(replace(sede, data=replace(sede.data, type=PropertyType.HEADQUARTERS)), NO_HISTORY)

    hotels = repository.list_by_type(PropertyType.HOTEL)

    assert [prop.property_id for prop in hotels] == ["p-a", "p-b"]
    assert [prop.property_id for prop in repository.list_by_type(PropertyType.HEADQUARTERS)] == [
        "p-sede"
    ]
