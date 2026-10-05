from __future__ import annotations

from datetime import UTC, datetime

import pytest

from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryPropertyRepository,
)

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _property(
    property_id: str,
    name: str,
    document: str,
    status: PropertyStatus = PropertyStatus.ACTIVE,
) -> Property:
    return Property(
        property_id=property_id,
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

    repository.save(prop)

    assert repository.get_by_id("p-1") == prop
    assert repository.get_by_id("p-2") is None


def test_GetByDocumentEncontraPeloCnpj() -> None:
    prop = _property("p-1", "Hotel A", "11111111000111")
    repository = InMemoryPropertyRepository([prop])

    assert repository.get_by_document("11111111000111") == prop
    assert repository.get_by_document("22222222000122") is None


def test_ListPageMostraInativasPorUltimoEOrdenaPorNome() -> None:
    repository = InMemoryPropertyRepository(
        [
            _property("p-1", "Hotel C", "11111111000111"),
            _property("p-2", "Hotel A", "22222222000122", PropertyStatus.INACTIVE),
            _property("p-3", "hotel b", "33333333000133", PropertyStatus.IMPLEMENTATION),
        ]
    )

    page = repository.list_page(offset=0, limit=10)

    assert [prop.property_id for prop in page.items] == ["p-3", "p-1", "p-2"]
    assert page.total_items == 3


def test_ListPageRespeitaOffsetELimit() -> None:
    repository = InMemoryPropertyRepository(
        [_property(f"p-{index}", f"Hotel {index}", f"{index:014d}") for index in range(5)]
    )

    page = repository.list_page(offset=2, limit=2)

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


def test_SaveComEventoGravaNaAuditoriaInformada() -> None:
    audit = InMemoryAuditRepository()
    repository = InMemoryPropertyRepository(audit_repository=audit)
    event = AuditEvent(
        event_id="audit-1",
        action=AuditAction.PROPERTY_CREATED,
        resource_type="property",
        resource_id="p-1",
        user_id="user-1",
        correlation_id=None,
    )

    repository.save(_property("p-1", "Hotel A", "11111111000111"), event)

    assert audit.list_events() == [event]


def test_SaveComEventoSemAuditoriaConfiguradaNaoGravaAPropriedade() -> None:
    repository = InMemoryPropertyRepository()
    event = AuditEvent(
        event_id="audit-1",
        action=AuditAction.PROPERTY_CREATED,
        resource_type="property",
        resource_id="p-1",
        user_id=None,
        correlation_id=None,
    )

    with pytest.raises(ValueError):
        repository.save(_property("p-1", "Hotel A", "11111111000111"), event)

    assert repository.get_by_id("p-1") is None
