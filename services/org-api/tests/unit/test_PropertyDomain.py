from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from org_api.domain.property import (
    Property,
    PropertyAlreadyInactiveError,
    PropertyData,
    PropertyStatus,
    PropertyType,
)

CREATED_AT = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _property(status: PropertyStatus = PropertyStatus.ACTIVE) -> Property:
    return Property(
        property_id="property-1",
        data=PropertyData(
            name="Sede Curitiba",
            document="46905193000120",
            type=PropertyType.HEADQUARTERS,
            status=status,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120 — Centro",
        ),
        created_at=CREATED_AT,
        updated_at=CREATED_AT,
    )


def test_PropertyDerivaNomeDaUfERegiaoDoStateCode() -> None:
    prop = _property()

    assert prop.state_name == "Paraná"
    assert prop.region == "south"


def test_PropertyAtivaEEmImplantacaoAceitamNovosVinculos() -> None:
    assert _property(PropertyStatus.ACTIVE).accepts_new_links is True
    assert _property(PropertyStatus.IMPLEMENTATION).accepts_new_links is True


def test_PropertyInativaNaoAceitaNovosVinculos() -> None:
    assert _property(PropertyStatus.INACTIVE).accepts_new_links is False


def test_InactivateMudaSituacaoParaInativaEAtualizaData() -> None:
    later = datetime(2026, 10, 6, 9, 0, tzinfo=UTC)

    inactive = _property().inactivate(updated_at=later)

    assert inactive.status is PropertyStatus.INACTIVE
    assert inactive.updated_at == later
    assert inactive.created_at == CREATED_AT


def test_InactivateRecusaPropriedadeJaInativa() -> None:
    with pytest.raises(PropertyAlreadyInactiveError):
        _property(PropertyStatus.INACTIVE).inactivate()


def test_WithDataSubstituiOsDadosEditaveisSemTrocarOIdentificador() -> None:
    prop = _property()
    new_data = replace(prop.data, name="Sede Nova")

    updated = prop.with_data(new_data)

    assert updated.property_id == "property-1"
    assert updated.data.name == "Sede Nova"
