"""Consulta do gestor organizacional (SPEC-035, T071, RN-ORG-113 a RN-ORG-116).

So a fonte `property` existe enquanto a SPEC-009 nao esta na `dev`; vale o principal da
lista de responsaveis da SPEC-013.
"""

from __future__ import annotations

from datetime import UTC, datetime

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.organizational_manager_queries import (
    NO_MANAGER,
    OrganizationalManager,
    OrganizationalManagerQueries,
)
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.repositories import InMemoryPropertyRepository

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


def _property(
    property_id: str,
    managers: tuple[PropertyManagerAssignment, ...] = (
        PropertyManagerAssignment("user-10", primary=True, started_at=NOW),
    ),
) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id[-1].zfill(4)}",
        data=PropertyData(
            name=f"Hotel {property_id}",
            document=f"4690519300012{property_id[-1]}",
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120 — Centro",
            managers=managers,
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _queries(*properties: Property) -> OrganizationalManagerQueries:
    repository = InMemoryPropertyRepository()
    for prop in properties:
        repository.save(prop, NO_HISTORY)

    return OrganizationalManagerQueries(properties=repository)


def test_PropriedadeAtivaDevolveOResponsavelPrincipal() -> None:
    queries = _queries(_property("property-1"))

    assert queries.resolve("property-1") == OrganizationalManager(
        manager_id="user-10", source="property"
    )


def test_SetorInformadoAindaResolvePelaPropriedade() -> None:
    queries = _queries(_property("property-1"))

    assert queries.resolve("property-1", "sector-1") == OrganizationalManager(
        manager_id="user-10", source="property"
    )


def test_PropriedadeInativaFicaSemGestor() -> None:
    queries = _queries(_property("property-1").inactivate(NOW))

    assert queries.resolve("property-1") == NO_MANAGER


def test_PropriedadeInexistenteFicaSemGestor() -> None:
    assert _queries().resolve("nao-existe") == NO_MANAGER


def test_PropriedadeAtivaSemResponsavelFicaSemGestor() -> None:
    queries = _queries(_property("property-1", managers=()))

    assert queries.resolve("property-1") == NO_MANAGER


def test_ComVariosResponsaveisValeSoOPrincipal() -> None:
    # Os adicionais nao substituem o principal (RN-ORG-116), mesmo vindo antes na lista.
    queries = _queries(
        _property(
            "property-1",
            managers=(
                PropertyManagerAssignment("user-11", primary=False, started_at=NOW),
                PropertyManagerAssignment("user-10", primary=True, started_at=NOW),
            ),
        )
    )

    assert queries.resolve("property-1") == OrganizationalManager(
        manager_id="user-10", source="property"
    )
