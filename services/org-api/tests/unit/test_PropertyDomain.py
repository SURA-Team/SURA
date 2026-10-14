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
    PropertyUpdate,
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


def test_PropertyUpdatePreservaOTipoAtualEAplicaOsDemaisCampos() -> None:
    """O tipo e imutavel depois do cadastro (revisao de 2026-10-05 do ADR-017)."""

    current = _property().data
    changes = PropertyUpdate(
        name="Sede Londrina",
        document=current.document,
        status=PropertyStatus.IMPLEMENTATION,
        state_code="PR",
        city="Londrina",
        zip_code="86000000",
        address_line="Rua Sergipe, 10",
        phone="4333330000",
    )

    data = changes.apply_to(current)

    assert data.type is PropertyType.HEADQUARTERS
    assert data.name == "Sede Londrina"
    assert data.status is PropertyStatus.IMPLEMENTATION
    assert data.city == "Londrina"
    assert data.phone == "4333330000"


def test_PropertyUpdateNaoTemCampoDeTipo() -> None:
    assert "type" not in PropertyUpdate.__dataclass_fields__


def test_PropriedadeNovaComecaNaVersaoUm() -> None:
    assert _property().version == 1


def test_WithDataSobeAVersaoEmUm() -> None:
    prop = _property()

    edited = prop.with_data(replace(prop.data, city="Londrina"))

    assert (prop.version, edited.version) == (1, 2)


def test_InactivateSobeAVersaoEmUm() -> None:
    assert _property().inactivate().version == 2


def test_VersaoSobeACadaEscritaSeguinte() -> None:
    prop = _property()

    twice = prop.with_data(replace(prop.data, city="A")).with_data(replace(prop.data, city="B"))

    assert twice.version == 3
