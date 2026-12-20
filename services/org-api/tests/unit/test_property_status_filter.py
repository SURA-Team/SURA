"""Traducao do `StatusFilter` na consulta de propriedades (SPEC-019, data-model.md, secao 1)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from property_query_support import property_query

from org_api.api.schemas.property import PropertyListQuery
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.status_filter import StatusFilter
from org_api.infrastructure.repositories import InMemoryPropertyRepository

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def _property(property_id: str, name: str, status: PropertyStatus) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=name,
            document=f"{property_id:0>14}"[-14:],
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


@pytest.fixture
def repository() -> InMemoryPropertyRepository:
    return InMemoryPropertyRepository(
        [
            _property("1", "Hotel C", PropertyStatus.ACTIVE),
            _property("2", "Hotel A", PropertyStatus.INACTIVE),
            _property("3", "Hotel B", PropertyStatus.ACTIVE),
        ]
    )


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (None, ["Hotel B", "Hotel C"]),
        (StatusFilter.ACTIVE, ["Hotel B", "Hotel C"]),
        (StatusFilter.INACTIVE, ["Hotel A"]),
        (StatusFilter.ALL, ["Hotel A", "Hotel B", "Hotel C"]),
    ],
)
def test_CadaValorTraduzASituacaoNaPaginaENoTotal(
    repository: InMemoryPropertyRepository,
    status: StatusFilter | None,
    expected: list[str],
) -> None:
    page = repository.list_page(property_query(status=status))

    assert [item.data.name for item in page.items] == expected
    assert page.total_items == len(expected)


def test_AllComEscopoFicaSoComAPropriedadeDoAlcance(
    repository: InMemoryPropertyRepository,
) -> None:
    page = repository.list_page(property_query(status=StatusFilter.ALL, property_ids=("2",)))

    assert [item.data.name for item in page.items] == ["Hotel A"]
    assert page.total_items == 1


@pytest.mark.parametrize("value", ["all", "active", "inactive"])
def test_SchemaAceitaOsTresValores(value: str) -> None:
    assert PropertyListQuery.model_validate({"status": value}).status is StatusFilter(value)


@pytest.mark.parametrize("value", ["implementation", "ALL", "", "todas"])
def test_SchemaRecusaOutrosValores(value: str) -> None:
    with pytest.raises(ValueError):
        PropertyListQuery.model_validate({"status": value})
