"""Escopo `property` de `structures.properties.read` (SPEC-020, US1; ADR-007; DEC-016).

Linhas de Estrutura Organizacional da tabela de casos de teste da spec
(`specs/020-escopo-de-permissoes/contracts/casos-de-teste-do-escopo.md`), com os perfis SE,
PR, SV e AM de `users_api_official_link_stub`. Quem consulta nos perfis PR e AM tem vinculo
na primeira propriedade cadastrada; no SV, nao tem vinculo. Cenarios 1, 2, 4 a 8 da US1.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from property_contract_support import ContractContext, contract_context
from users_api_official_link_stub import (
    REQUESTER_ID,
    OfficialLinkStub,
    scope_principal,
)

from org_api.api.dependencies import (
    get_official_link_reader,
    get_permission_resolver,
    get_property_manager_directory,
)
from org_api.application.ports.official_link import OfficialLink
from org_api.domain.audit import AuditAction
from org_api.domain.permissions import PROPERTIES_READ, GrantedPermission, Principal
from org_api.main import app

PROPERTIES = "/api/v1/properties"
# `listPropertyLinkedUsers` tambem exige `users.links.read`, que aqui vem sem escopo.
LINKS_READ = GrantedPermission("users.links.read")


@dataclass
class ScopeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        return scope_principal(access_token, PROPERTIES_READ, extra=(LINKS_READ,))


@dataclass
class Scope:
    ctx: ContractContext
    links: OfficialLinkStub
    own: str
    other: str

    def get(self, profile: str, path: str, **params: str):
        return self.ctx.raw_client.get(
            path, params=params, headers={"Authorization": f"Bearer {profile}"}
        )


@pytest.fixture
def scope() -> Iterator[Scope]:
    context = contract_context()
    ctx = next(context)
    own = ctx.create()["id"]
    other = ctx.create(name="Rede Andrade Litoral", document="11222333000181")["id"]
    links = OfficialLinkStub(
        links={REQUESTER_ID: OfficialLink(own, "sector-reception", "jt-recepcionista")}
    )
    app.dependency_overrides[get_permission_resolver] = ScopeResolver
    app.dependency_overrides[get_official_link_reader] = lambda: links
    app.dependency_overrides[get_property_manager_directory] = lambda: ctx.managers
    try:
        yield Scope(ctx, links, own, other)
    finally:
        context.close()


def _assert_forbidden(response) -> None:
    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "FORBIDDEN"
    assert error["details"] == {"requiredPermission": PROPERTIES_READ}


@pytest.mark.parametrize("profile", ["SE", "AM", "PR"])
def test_ListaTrazSoOAlcanceComTotalCoerente(scope: Scope, profile: str) -> None:
    response = scope.get(profile, PROPERTIES)

    assert response.status_code == 200
    data = response.json()["data"]
    expected = {scope.own} if profile == "PR" else {scope.own, scope.other}
    assert {item["id"] for item in data["items"]} == expected
    assert data["pagination"]["totalItems"] == len(expected)


@pytest.mark.parametrize(
    "path",
    [PROPERTIES, "/api/v1/properties/form-options", "/api/v1/properties/managers"],
)
def test_SemVinculoRetorna403(scope: Scope, path: str) -> None:
    # FR-011: recusa, e nao lista vazia.
    _assert_forbidden(scope.get("SV", path))


@pytest.mark.parametrize("profile, allowed", [("SE", True), ("AM", True), ("PR", True), ("SV", False)])
def test_DetalheDaPropriaPropriedade(scope: Scope, profile: str, allowed: bool) -> None:
    response = scope.get(profile, f"{PROPERTIES}/{scope.own}")

    if allowed:
        assert response.status_code == 200
    else:
        _assert_forbidden(response)


@pytest.mark.parametrize("profile, allowed", [("SE", True), ("AM", True), ("PR", False), ("SV", False)])
def test_DetalheDeOutraPropriedade(scope: Scope, profile: str, allowed: bool) -> None:
    response = scope.get(profile, f"{PROPERTIES}/{scope.other}")

    if allowed:
        assert response.status_code == 200
    else:
        _assert_forbidden(response)


@pytest.mark.parametrize("profile", ["PR", "SV"])
def test_DetalheInexistenteComEscopoRetorna403(scope: Scope, profile: str) -> None:
    # DEC-016, q1: a resposta nao revela se a propriedade existe.
    _assert_forbidden(scope.get(profile, f"{PROPERTIES}/nao-existe"))


def test_DetalheInexistenteSemEscopoRetorna404(scope: Scope) -> None:
    response = scope.get("SE", f"{PROPERTIES}/nao-existe")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROPERTY_NOT_FOUND"


@pytest.mark.parametrize("profile, allowed", [("SE", True), ("PR", True), ("SV", False)])
def test_ColaboradoresDaPropriaPropriedade(scope: Scope, profile: str, allowed: bool) -> None:
    response = scope.get(profile, f"{PROPERTIES}/{scope.own}/linked-users")

    if allowed:
        assert response.status_code == 200
    else:
        _assert_forbidden(response)


def test_ColaboradoresDeOutraPropriedadeComEscopoRetorna403(scope: Scope) -> None:
    _assert_forbidden(scope.get("PR", f"{PROPERTIES}/{scope.other}/linked-users"))


def test_SemEscopoNaoConsultaOVinculo(scope: Scope) -> None:
    scope.get("SE", PROPERTIES)
    scope.get("AM", f"{PROPERTIES}/{scope.own}")

    assert scope.links.calls == []


@pytest.mark.parametrize("path", [PROPERTIES, "/api/v1/properties/form-options"])
def test_VinculoIndisponivelRetorna503SoParaQuemTemEscopo(scope: Scope, path: str) -> None:
    scope.links.unavailable = True

    assert scope.get("SE", path).status_code == 200
    response = scope.get("PR", path)
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


def test_OpcoesDoFormularioComEscopoEVinculo(scope: Scope) -> None:
    assert scope.get("PR", "/api/v1/properties/form-options").status_code == 200


def test_ResponsaveisSemPropertyIdComEscopoSeguemSemPropriedade(scope: Scope) -> None:
    # Cadastro de propriedade nova: so os candidatos sem escopo (DEC-016, q5).
    scope.ctx.managers.property_ids.clear()

    response = scope.get("PR", "/api/v1/properties/managers")

    assert response.status_code == 200
    assert scope.ctx.managers.property_ids == [None]


@pytest.mark.parametrize("profile", ["SE", "PR"])
def test_ResponsaveisDaPropriaPropriedadeRepassamOPropertyId(scope: Scope, profile: str) -> None:
    scope.ctx.managers.property_ids.clear()

    response = scope.get(profile, "/api/v1/properties/managers", propertyId=scope.own)

    assert response.status_code == 200
    assert scope.ctx.managers.property_ids == [scope.own]


def test_ResponsaveisDeOutraPropriedadeComEscopoRetorna403(scope: Scope) -> None:
    scope.ctx.managers.property_ids.clear()

    _assert_forbidden(scope.get("PR", "/api/v1/properties/managers", propertyId=scope.other))
    assert scope.ctx.managers.property_ids == []


def test_RecusaPorEscopoERegistradaNaAuditoria(scope: Scope) -> None:
    scope.get("PR", f"{PROPERTIES}/{scope.other}")

    assert any(
        event.action == AuditAction.ACCESS_FORBIDDEN for event in scope.ctx.audit.list_events()
    )


def test_403DoServicoDeUsuariosVoltaComo403EnaoComo503(scope: Scope) -> None:
    # SPEC-020, D6; DEC-016, q3.
    scope.ctx.user_links.forbidden = "users.links.read"

    response = scope.get("SE", f"{PROPERTIES}/{scope.own}/linked-users")

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": "users.links.read"}
