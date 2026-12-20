"""Alcance do escopo das permissoes (SPEC-020, modelo de dados, tabela "Alcance")."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from users_api.application.errors import PermissionDeniedError
from users_api.application.permission_checks import resolve_reach
from users_api.application.ports.official_link import UserOfficialLink
from users_api.domain.permissions import GrantedPermission, Principal
from users_api.domain.scope import Reach, in_scope, reach_of
from users_api.domain.user_query import OfficialLinkIds

PERMISSION = "users.users.read"
P1_RECEPCAO = OfficialLinkIds("property-1", "sector-reception", "jt-1")
P1_COZINHA = OfficialLinkIds("property-1", "sector-kitchen", "jt-2")
P2_RECEPCAO = OfficialLinkIds("property-2", "sector-reception", "jt-1")


@dataclass
class FakeLinks:
    links: dict[str, OfficialLinkIds | None]
    calls: int = 0

    def find(self, user_id: str) -> UserOfficialLink | None:
        self.calls += 1
        if user_id not in self.links:
            return None
        return UserOfficialLink(user_id, self.links[user_id])


def _principal(*scopes: str | None, user_id: str | None = "eu") -> Principal:
    return Principal(tuple(GrantedPermission(PERMISSION, s) for s in scopes), user_id=user_id)


def test_InScopePropertyAlcancaAPropriaPropriedade() -> None:
    assert in_scope("property", P1_RECEPCAO, P1_COZINHA)
    assert not in_scope("property", P1_RECEPCAO, P2_RECEPCAO)


def test_InScopeSectorUsaOParPropriedadeESetor() -> None:
    # O mesmo setor em outra propriedade fica fora (ADR-017, FR-012).
    assert in_scope("sector", P1_RECEPCAO, P1_RECEPCAO)
    assert not in_scope("sector", P1_RECEPCAO, P1_COZINHA)
    assert not in_scope("sector", P1_RECEPCAO, P2_RECEPCAO)


def test_InScopeEscopoNaoAvaliadoNaoAlcancaNada() -> None:
    assert not in_scope("team", P1_RECEPCAO, P1_RECEPCAO)


def test_SemEscopoEIrrestrito() -> None:
    reach = reach_of({None}, None)

    assert reach == Reach.everything()
    assert reach.covers(P2_RECEPCAO)
    assert reach.covers(None)
    assert reach.covers_property("property-2")


def test_ConcessaoSemEscopoPrevaleceSobreAComEscopo() -> None:
    # Perfil AM: a mesma permissao com escopo num perfil e sem escopo em outro.
    assert reach_of({"property", None}, P1_RECEPCAO) == Reach.everything()


def test_SoComEscopoESemVinculoNaoAlcancaNada() -> None:
    reach = reach_of({"property"}, None)

    assert reach is not None
    assert not reach.covers(P1_RECEPCAO)
    assert not reach.covers_property("property-1")


def test_PropertyAlcancaAPropriedadeDoVinculo() -> None:
    reach = reach_of({"property"}, P1_RECEPCAO)

    assert reach is not None
    assert reach.covers(P1_COZINHA)
    assert not reach.covers(P2_RECEPCAO)
    assert reach.covers_property("property-1")
    assert not reach.covers_property("property-2")
    assert not reach.sector_only


def test_SectorAlcancaOParPropriedadeESetor() -> None:
    reach = reach_of({"sector"}, P1_RECEPCAO)

    assert reach is not None
    assert reach.covers(P1_RECEPCAO)
    assert not reach.covers(P1_COZINHA)
    assert not reach.covers(P2_RECEPCAO)
    # `users.links.read` so aceita `property`: o setor nao alcanca a propriedade inteira.
    assert not reach.covers_property("property-1")
    assert reach.sector_only


def test_PropertyESectorDePerfisDiferentesSeSomam() -> None:
    reach = reach_of({"property", "sector"}, P1_RECEPCAO)

    assert reach is not None
    assert reach.covers(P1_COZINHA)
    assert not reach.covers(P2_RECEPCAO)


def test_AlvoSemVinculoFicaForaDeQualquerEscopo() -> None:
    # O inativo nao tem vinculo (RN-USER-82, FR-009).
    reach = reach_of({"property"}, P1_RECEPCAO)

    assert reach is not None
    assert not reach.covers(None)


def test_SemAPermissaoNaoHaAlcance() -> None:
    assert reach_of(set(), P1_RECEPCAO) is None
    assert reach_of({"team"}, P1_RECEPCAO) is None


def test_ResolveReachSemEscopoNaoLeOVinculo() -> None:
    links = FakeLinks({"eu": P1_RECEPCAO})

    assert resolve_reach(_principal(None), PERMISSION, links) == Reach.everything()
    assert links.calls == 0


def test_ResolveReachComEscopoUsaOVinculoDeQuemChama() -> None:
    links = FakeLinks({"eu": P1_RECEPCAO})

    reach = resolve_reach(_principal("property"), PERMISSION, links)

    assert reach == Reach(unrestricted=False, link=P1_RECEPCAO, scopes=frozenset({"property"}))


@pytest.mark.parametrize(
    "principal, links",
    [
        # Sem a permissao.
        (Principal((), user_id="eu"), {"eu": P1_RECEPCAO}),
        # So com escopo nao avaliado.
        (_principal("team"), {"eu": P1_RECEPCAO}),
        # So com escopo e sem vinculo oficial (FR-011).
        (_principal("property"), {"eu": None}),
        # Usuario do token que nao existe.
        (_principal("property"), {}),
        # Sem usuario no token.
        (_principal("property", user_id=None), {"eu": P1_RECEPCAO}),
    ],
)
def test_ResolveReachRecusaCom403(
    principal: Principal, links: dict[str, OfficialLinkIds | None]
) -> None:
    with pytest.raises(PermissionDeniedError):
        resolve_reach(principal, PERMISSION, FakeLinks(links))
