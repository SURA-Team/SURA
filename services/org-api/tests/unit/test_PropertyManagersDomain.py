"""Regras da lista de responsaveis da propriedade (SPEC-013, ADR-040; T007 e T040).

Cobrem os cenarios 1.1 a 1.4, 2.1 a 2.4 e 2.7 no dominio, a ordem das recusas do
research D3 e a separacao entre responsavel da propriedade e responsavel do setor
(cenario 4.2).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from org_api.domain.property_managers import (
    MAX_PROPERTY_MANAGERS,
    OrganizationalReference,
    PropertyManagerAssignment,
    PropertyManagersInvalidError,
    new_manager_positions,
    order_managers,
    organizational_reference,
    primary_manager,
    resolve_managers,
)

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
BEFORE = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)


def _item(user_id: str, primary: bool = False) -> PropertyManagerAssignment:
    return PropertyManagerAssignment(user_id=user_id, primary=primary)


def _stored(user_id: str, primary: bool, started_at: datetime = BEFORE) -> PropertyManagerAssignment:
    return PropertyManagerAssignment(user_id=user_id, primary=primary, started_at=started_at)


def _field_of(requested: list[PropertyManagerAssignment]) -> str:
    with pytest.raises(PropertyManagersInvalidError) as exc:
        resolve_managers(requested, (), NOW)
    return exc.value.field


def test_Cenario1_1_DoisResponsaveisComUmPrincipalGuardaPrincipalPrimeiro() -> None:
    resolved = resolve_managers([_item("user-20"), _item("user-10", primary=True)], (), NOW)

    assert [(m.user_id, m.primary) for m in resolved] == [("user-10", True), ("user-20", False)]
    assert all(m.started_at == NOW for m in resolved)


def test_Cenario1_2_ItemUnicoSemPrimaryViraOPrincipal() -> None:
    resolved = resolve_managers([_item("user-10")], (), NOW)

    assert resolved == (_stored("user-10", True, NOW),)


def test_ItemUnicoMarcadoComoNaoPrincipalContinuaPrincipal() -> None:
    # RN-ORG-35: um unico responsavel e sempre o principal.
    resolved = resolve_managers([PropertyManagerAssignment("user-10", primary=False)], (), NOW)

    assert primary_manager(resolved) == _stored("user-10", True, NOW)


def test_Cenario1_3_DoisItensSemPrincipalSaoRecusadosNoCampoManagers() -> None:
    assert _field_of([_item("user-10"), _item("user-20")]) == "managers"


def test_Cenario1_3_DoisPrincipaisSaoRecusadosNoCampoManagers() -> None:
    assert _field_of([_item("user-10", True), _item("user-20", True)]) == "managers"


def test_Cenario1_4_IdRepetidoERecusadoNaPosicaoDaRepeticao() -> None:
    field = _field_of([_item("user-10", True), _item("user-20"), _item("user-10")])

    assert field == "managers[2].id"


def test_Cenario2_4_ListaVaziaERecusadaNoCampoManagers() -> None:
    assert _field_of([]) == "managers"


def test_FR011_SeisItensSaoRecusadosNoCampoManagers() -> None:
    requested = [_item(f"user-{n}", primary=n == 1) for n in range(1, MAX_PROPERTY_MANAGERS + 2)]

    assert MAX_PROPERTY_MANAGERS == 5
    assert _field_of(requested) == "managers"


def test_CincoItensSaoAceitos() -> None:
    requested = [_item(f"user-{n}", primary=n == 1) for n in range(1, 6)]

    assert len(resolve_managers(requested, (), NOW)) == 5


def test_OrdemDasRecusasDoD3_LimiteAntesDaRepeticaoEDoPrincipal() -> None:
    # Seis itens, com repeticao e sem principal: vale primeiro o limite (research D3).
    requested = [_item("user-1")] * 6

    assert _field_of(requested) == "managers"


def test_OrdemDasRecusasDoD3_RepeticaoAntesDoPrincipal() -> None:
    # Repetido e com dois principais: vale primeiro a repeticao.
    assert _field_of([_item("user-1", True), _item("user-1", True)]) == "managers[1].id"


def test_Cenario2_1_QuemContinuaMantemOInicioEONovoEntraComoAdicional() -> None:
    current = (_stored("user-10", True),)

    resolved = resolve_managers([_item("user-10", True), _item("user-20")], current, NOW)

    assert resolved == (_stored("user-10", True, BEFORE), _stored("user-20", False, NOW))
    assert new_manager_positions([_item("user-10", True), _item("user-20")], current) == (
        (1, "user-20"),
    )


def test_Cenario2_2_TrocaDoPrincipalMantemOAnteriorComoAdicional() -> None:
    current = (_stored("user-10", True), _stored("user-20", False))

    resolved = resolve_managers([_item("user-10"), _item("user-20", True)], current, NOW)

    assert [(m.user_id, m.primary) for m in resolved] == [("user-20", True), ("user-10", False)]
    assert new_manager_positions([_item("user-10"), _item("user-20", True)], current) == ()


def test_Cenario2_3_RetirarOPrincipalSemIndicarOutroERecusado() -> None:
    current = (_stored("user-10", True), _stored("user-20", False))

    with pytest.raises(PropertyManagersInvalidError) as exc:
        resolve_managers([_item("user-20"), _item("user-30")], current, NOW)

    # O servidor nunca promove um adicional por conta propria (RN-ORG-38).
    assert exc.value.field == "managers"


def test_AdicionaisSeguemAOrdemDeInicioDaResponsabilidade() -> None:
    managers = (
        _stored("user-30", False, NOW),
        _stored("user-20", False, BEFORE),
        _stored("user-10", True, NOW),
    )

    assert [m.user_id for m in order_managers(managers)] == ["user-10", "user-20", "user-30"]


def test_PrincipalDeListaVaziaENenhum() -> None:
    assert primary_manager(()) is None


def test_Cenario4_2_ResponsavelDoSetorNaoEntraNaListaDaPropriedade() -> None:
    # A lista da propriedade so tem quem foi informado nela: o responsavel do setor na
    # propriedade (ADR-036) nao aparece em `managers`, e vice-versa (RN-ORG-52 e RN-ORG-53).
    property_managers = resolve_managers([_item("user-10")], (), NOW)
    sector_manager_ids = {"user-77"}

    assert {m.user_id for m in property_managers}.isdisjoint(sector_manager_ids)


def test_Cenario4_1_SemResponsavelDoSetorAReferenciaEOPrincipalDaPropriedade() -> None:
    property_managers = (_stored("user-20", False), _stored("user-10", True))

    reference = organizational_reference(property_managers)

    assert reference == OrganizationalReference("property", "user-10")


def test_ComResponsavelDoSetorAReferenciaEOPrincipalDoSetor() -> None:
    property_managers = (_stored("user-10", True),)
    sector_managers = (_stored("user-77", False), _stored("user-78", True))

    assert organizational_reference(property_managers, sector_managers) == (
        OrganizationalReference("sector", "user-78")
    )


def test_PropriedadeSemResponsaveisNaoTemReferencia() -> None:
    assert organizational_reference(()) == OrganizationalReference("property", None)
