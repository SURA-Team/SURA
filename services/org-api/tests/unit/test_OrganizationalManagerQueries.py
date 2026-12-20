"""Gestor organizacional de um par (SPEC-035, T071; SPEC-038, T003; RN-ORG-113 a
RN-ORG-116).

O responsavel especifico principal do setor (SPEC-009) vence o principal da propriedade
(SPEC-013); os adicionais nunca contam.
"""

from __future__ import annotations

from managed_units_support import NOW, Structure, build_property

from org_api.application.organizational_manager_queries import (
    NO_MANAGER,
    OrganizationalManager,
)


def _structure(*properties) -> Structure:
    structure = Structure()
    for prop in properties or (build_property("property-1", "Hotel Batel"),):
        structure.add_property(prop)
    return structure


def test_PropriedadeAtivaDevolveOResponsavelPrincipal() -> None:
    assert _structure().queries().resolve("property-1") == OrganizationalManager(
        manager_id="user-10", source="property"
    )


def test_SetorSemPrincipalProprioResolvePelaPropriedade() -> None:
    assert _structure().queries().resolve("property-1", "sector-1") == OrganizationalManager(
        manager_id="user-10", source="property"
    )


def test_SetorComPrincipalProprioResolvePeloSetor() -> None:
    structure = _structure()
    structure.set_sector_managers("property-1", "sector-1", "user-20", "user-21")

    queries = structure.queries()

    assert queries.resolve("property-1", "sector-1") == OrganizationalManager(
        manager_id="user-20", source="sector"
    )
    # Sem o setor, ou noutro setor, continua o da propriedade.
    assert queries.resolve("property-1").manager_id == "user-10"
    assert queries.resolve("property-1", "sector-2").manager_id == "user-10"


def test_OPrincipalDoSetorTemComoGestorOPrincipalDaPropriedade() -> None:
    # DEC-093: ninguem e gestor de si mesmo pelo setor.
    structure = _structure()
    structure.set_sector_managers("property-1", "sector-1", "user-20", "user-21")
    queries = structure.queries()

    assert queries.resolve("property-1", "sector-1", "user-20") == OrganizationalManager(
        manager_id="user-10", source="property"
    )
    # O adicional e os demais colaboradores continuam com o principal do setor.
    assert queries.resolve("property-1", "sector-1", "user-21") == OrganizationalManager(
        manager_id="user-20", source="sector"
    )


def test_PropriedadeInativaFicaSemGestorMesmoComPrincipalDoSetor() -> None:
    structure = _structure(build_property("property-1", "Hotel Batel").inactivate(NOW))
    structure.set_sector_managers("property-1", "sector-1", "user-20")

    assert structure.queries().resolve("property-1", "sector-1") == NO_MANAGER


def test_PropriedadeInexistenteFicaSemGestor() -> None:
    assert _structure().queries().resolve("nao-existe") == NO_MANAGER


def test_PropriedadeAtivaSemResponsavelFicaSemGestor() -> None:
    structure = _structure(build_property("property-1", "Hotel Batel", primary=None))

    assert structure.queries().resolve("property-1") == NO_MANAGER


def test_ComVariosResponsaveisValeSoOPrincipal() -> None:
    # Os adicionais nao substituem o principal (RN-ORG-116).
    structure = _structure(
        build_property("property-1", "Hotel Batel", primary="user-10", additional=("user-11",))
    )

    assert structure.queries().resolve("property-1") == OrganizationalManager(
        manager_id="user-10", source="property"
    )
