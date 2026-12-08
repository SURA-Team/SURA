"""Consulta do gestor organizacional (SPEC-035, T071, RN-ORG-113 a RN-ORG-116).

So a fonte `property` existe enquanto a SPEC-009 e a SPEC-013 nao estao na `dev`.
"""

from __future__ import annotations

from datetime import UTC, datetime

from org_api.application.organizational_manager_queries import (
    NO_MANAGER,
    OrganizationalManager,
    OrganizationalManagerQueries,
)
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.infrastructure.repositories import InMemoryPropertyRepository

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


def _property(property_id: str, manager_id: str | None = "user-10") -> Property:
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
            manager_id=manager_id,
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _queries(*properties: Property) -> OrganizationalManagerQueries:
    repository = InMemoryPropertyRepository()
    for prop in properties:
        repository.save(prop)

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
    queries = _queries(_property("property-1", manager_id=None))

    assert queries.resolve("property-1") == NO_MANAGER
