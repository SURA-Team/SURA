from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

from property_query_support import property_query

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.infrastructure.repositories import InMemoryPropertyRepository

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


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
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def test_SaveEGetByIdDevolvemAPropriedade() -> None:
    repository = InMemoryPropertyRepository()
    prop = _property("p-1", "Hotel A", "11111111000111")

    repository.save(prop, NO_HISTORY)

    assert repository.get_by_id("p-1") == prop
    assert repository.get_by_id("p-2") is None


def test_GetByDocumentEncontraPeloCnpj() -> None:
    prop = _property("p-1", "Hotel A", "11111111000111")
    repository = InMemoryPropertyRepository([prop])

    assert repository.get_by_document("11111111000111") == prop
    assert repository.get_by_document("22222222000122") is None


def test_ListPageOmiteInativasEOrdenaPorNome() -> None:
    repository = InMemoryPropertyRepository(
        [
            _property("p-1", "Hotel C", "11111111000111"),
            _property("p-2", "Hotel A", "22222222000122", PropertyStatus.INACTIVE),
            _property("p-3", "hotel b", "33333333000133", PropertyStatus.ACTIVE),
        ]
    )

    page = repository.list_page(property_query())

    assert [prop.property_id for prop in page.items] == ["p-3", "p-1"]
    assert page.total_items == 2


def test_ListPageRespeitaOffsetELimit() -> None:
    repository = InMemoryPropertyRepository(
        [_property(f"p-{index}", f"Hotel {index}", f"{index:014d}") for index in range(5)]
    )

    page = repository.list_page(property_query(offset=2, limit=2))

    assert [prop.property_id for prop in page.items] == ["p-2", "p-3"]
    assert page.total_items == 5


def test_ListSelectableOmitePropriedadesInativas() -> None:
    repository = InMemoryPropertyRepository(
        [
            _property("p-1", "Hotel A", "11111111000111"),
            _property("p-2", "Hotel B", "22222222000122", PropertyStatus.INACTIVE),
        ]
    )

    assert [prop.property_id for prop in repository.list_selectable()] == ["p-1"]


def test_SaveAceitaAVersaoSeguinteDaGravada() -> None:
    repository = InMemoryPropertyRepository([_property("p-1", "Hotel A", "11111111000111")])
    stored = repository.get_by_id("p-1")

    repository.save(stored.with_data(stored.data), NO_HISTORY)

    assert repository.get_by_id("p-1").version == 2


def test_SaveRecusaVersaoJaGravadaPorOutraEscrita() -> None:
    import pytest

    from org_api.application.errors import PreconditionFailedError

    repository = InMemoryPropertyRepository([_property("p-1", "Hotel A", "11111111000111")])
    lida = repository.get_by_id("p-1")
    repository.save(lida.with_data(lida.data), NO_HISTORY)  # primeira escrita, a partir da versao 1

    with pytest.raises(PreconditionFailedError):
        repository.save(lida.with_data(lida.data), NO_HISTORY)  # segunda, tambem a partir da versao 1

    assert repository.get_by_id("p-1").version == 2


def test_SaveRecusaVersaoQuePulaAGravada() -> None:
    import pytest

    from org_api.application.errors import PreconditionFailedError

    repository = InMemoryPropertyRepository([_property("p-1", "Hotel A", "11111111000111")])
    stored = repository.get_by_id("p-1")

    with pytest.raises(PreconditionFailedError):
        repository.save(replace(stored, version=stored.version + 2), NO_HISTORY)


def test_CountByTypeContaSoAsAtivasDeCadaTipo() -> None:
    """TASK-ORG-015: base do `propertiesCount` do setor (ADR-017)."""

    repository = InMemoryPropertyRepository()
    repository.save(_property("p1", "Hotel A", "11111111000101"), NO_HISTORY)
    repository.save(_property("p2", "Hotel B", "11111111000102", PropertyStatus.ACTIVE), NO_HISTORY)
    repository.save(_property("p3", "Hotel C", "11111111000103", PropertyStatus.INACTIVE), NO_HISTORY)
    sede = _property("p4", "Sede", "11111111000104")
    repository.save(replace(sede, data=replace(sede.data, type=PropertyType.HEADQUARTERS)), NO_HISTORY)

    assert repository.count_by_type() == {PropertyType.HOTEL: 2, PropertyType.HEADQUARTERS: 1}


def test_CountByTypeSemPropriedadesDevolveZeroParaCadaTipo() -> None:
    assert InMemoryPropertyRepository().count_by_type() == {PropertyType.HOTEL: 0, PropertyType.HEADQUARTERS: 0}


def test_ListByTypeTrazTodasAsPropriedadesDoTipoInclusiveInativasPorNome() -> None:
    """Base da retirada de setor do tipo (TASK-USER-012)."""

    repository = InMemoryPropertyRepository()
    repository.save(_property("p-b", "Hotel B", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-a", "Hotel A", "22222222000122", PropertyStatus.INACTIVE), NO_HISTORY)
    sede = _property("p-sede", "Sede", "33333333000133")
    repository.save(replace(sede, data=replace(sede.data, type=PropertyType.HEADQUARTERS)), NO_HISTORY)

    hotels = repository.list_by_type(PropertyType.HOTEL)

    assert [prop.property_id for prop in hotels] == ["p-a", "p-b"]
    assert [prop.property_id for prop in repository.list_by_type(PropertyType.HEADQUARTERS)] == [
        "p-sede"
    ]


def test_ListPageFiltraPeloAlcanceDoEscopo() -> None:
    # SPEC-020, D4: o alcance vale igual na pagina e no total.
    repository = InMemoryPropertyRepository()
    repository.save(_property("p-1", "Hotel A", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-2", "Hotel B", "22222222000122"), NO_HISTORY)

    page = repository.list_page(property_query(property_ids=("p-1",)))

    assert [prop.property_id for prop in page.items] == ["p-1"]
    assert page.total_items == 1
