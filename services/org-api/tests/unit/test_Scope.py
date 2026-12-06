"""Alcance do escopo `property` (SPEC-020, modelo de dados, tabela "Alcance")."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from org_api.application.errors import DependencyUnavailableError, PermissionDeniedError
from org_api.application.ports.official_link import (
    OfficialLink,
    OfficialLinkUnavailableError,
)
from org_api.application.scope_checks import resolve_property_reach
from org_api.domain.permissions import (
    PERMISSION_ALLOWED_SCOPES,
    PROPERTIES_READ,
    PROPERTY_SECTOR_MANAGERS_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.domain.scope import (
    HistoryTarget,
    PropertyReach,
    needs_official_link,
    reach_of,
)

LINK_P1 = OfficialLink("property-1", "sector-reception", "jt-1")


@dataclass
class FakeLinks:
    links: dict[str, OfficialLink | None] = field(default_factory=dict)
    error: Exception | None = None
    calls: list[str] = field(default_factory=list)

    def official_link(self, user_id: str) -> OfficialLink | None:
        self.calls.append(user_id)
        if self.error is not None:
            raise self.error
        return self.links.get(user_id)


def _principal(*scopes: str | None, user_id: str | None = "eu") -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(PROPERTIES_READ, s) for s in scopes),
    )


def test_EscoposAceitosSaoOsDoModeloDeDados() -> None:
    assert PERMISSION_ALLOWED_SCOPES == {
        "structures.properties.read": ("property",),
        "structures.properties.manage": ("property",),
        "structures.propertySectorManagers.update": ("property",),
        "structures.history.read": ("property",),
    }


def test_SemEscopoEIrrestritoEDispensaOVinculo() -> None:
    assert reach_of({None}, None) == PropertyReach.everything()
    assert reach_of({None, "property"}, None) == PropertyReach.everything()
    assert not needs_official_link({None, "property"})


def test_SoComPropertyPrecisaDoVinculo() -> None:
    assert needs_official_link({"property"})
    assert not needs_official_link({"team"})
    assert not needs_official_link(set())


def test_PropertyAlcancaSoAPropriedadeDoVinculo() -> None:
    reach = reach_of({"property"}, "property-1")

    assert reach is not None
    assert reach.covers("property-1")
    assert not reach.covers("property-2")


def test_SemVinculoNaoAlcancaNada() -> None:
    reach = reach_of({"property"}, None)

    assert reach is not None
    assert not reach.covers("property-1")


def test_SemAPermissaoNaoHaAlcance() -> None:
    assert reach_of(set(), "property-1") is None
    assert reach_of({"team"}, "property-1") is None


@pytest.mark.parametrize(
    "target, property_id, expected",
    [
        (HistoryTarget.PROPERTY, "property-1", True),
        (HistoryTarget.PROPERTY, "property-2", False),
        (HistoryTarget.PROPERTY_SECTOR, "property-1", True),
        (HistoryTarget.PROPERTY_SECTOR, "property-2", False),
        # Setor e cargo nao pertencem a uma so propriedade (FR-009; DEC-016, q7).
        (HistoryTarget.SECTOR, None, False),
        (HistoryTarget.JOB_TITLE, None, False),
        (HistoryTarget.SECTOR, "property-1", False),
    ],
)
def test_HistoricoComEscopoProperty(
    target: HistoryTarget, property_id: str | None, expected: bool
) -> None:
    reach = PropertyReach(unrestricted=False, property_id="property-1")

    assert reach.covers_history(target, property_id) is expected


@pytest.mark.parametrize("target", list(HistoryTarget))
def test_HistoricoSemEscopoAlcancaTudo(target: HistoryTarget) -> None:
    assert PropertyReach.everything().covers_history(target, None)


def test_ResolveSemEscopoNaoConsultaOVinculo() -> None:
    links = FakeLinks({"eu": LINK_P1})

    assert resolve_property_reach(_principal(None), PROPERTIES_READ, links).unrestricted
    assert links.calls == []


def test_ResolveComEscopoUsaAPropriedadeDoVinculo() -> None:
    links = FakeLinks({"eu": LINK_P1})

    reach = resolve_property_reach(_principal("property"), PROPERTIES_READ, links)

    assert reach == PropertyReach(unrestricted=False, property_id="property-1")
    assert links.calls == ["eu"]


@pytest.mark.parametrize(
    "principal, links",
    [
        (Principal(user_id="eu", permissions=()), {"eu": LINK_P1}),
        (_principal("team"), {"eu": LINK_P1}),
        # So com escopo e sem vinculo oficial (FR-011).
        (_principal("property"), {"eu": None}),
        (_principal("property"), {}),
        (_principal("property", user_id=None), {"eu": LINK_P1}),
    ],
)
def test_ResolveRecusaCom403(principal: Principal, links: dict[str, OfficialLink | None]) -> None:
    with pytest.raises(PermissionDeniedError):
        resolve_property_reach(principal, PROPERTIES_READ, FakeLinks(links))


def test_ResolveComOServicoDeUsuariosIndisponivelResponde503() -> None:
    links = FakeLinks(error=OfficialLinkUnavailableError())

    with pytest.raises(DependencyUnavailableError):
        resolve_property_reach(_principal("property"), PROPERTIES_READ, links)


# `structures.propertySectorManagers.update` com o escopo `property` (SPEC-009, T038;
# ADR-036 e research D8): o mesmo calculo, com a permissao da troca.


def test_TrocaDeResponsaveisDoSetorComEscopoAlcancaSoAPropriedadeDoVinculo() -> None:
    principal = Principal(
        user_id="eu",
        permissions=(GrantedPermission(PROPERTY_SECTOR_MANAGERS_UPDATE, "property"),),
    )

    reach = resolve_property_reach(
        principal, PROPERTY_SECTOR_MANAGERS_UPDATE, FakeLinks({"eu": LINK_P1})
    )

    assert reach == PropertyReach(unrestricted=False, property_id="property-1")
    assert PERMISSION_ALLOWED_SCOPES[PROPERTY_SECTOR_MANAGERS_UPDATE] == ("property",)


def test_LeituraDePropriedadeNaoDaATrocaDeResponsaveisDoSetor() -> None:
    with pytest.raises(PermissionDeniedError) as error:
        resolve_property_reach(
            _principal(None), PROPERTY_SECTOR_MANAGERS_UPDATE, FakeLinks({"eu": LINK_P1})
        )

    assert error.value.required_permission == PROPERTY_SECTOR_MANAGERS_UPDATE
