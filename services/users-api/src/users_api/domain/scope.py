"""Alcance do escopo das permissoes (ADR-007, secao "Avaliacao do escopo nas operacoes").

O alcance de quem faz a requisicao, para uma permissao, sai das concessoes dela e do
vinculo oficial da pessoa (SPEC-020, pesquisa D2):

- alguma concessao sem escopo: alcance irrestrito;
- so concessoes com escopo: a propriedade do vinculo (`property`) ou o par propriedade e
  setor do vinculo (`sector`); os escopos concedidos por perfis diferentes se somam;
- so concessoes com escopo e sem vinculo oficial: nenhum alcance, e a operacao responde
  403 (FR-011). Quem decide o 403 e a aplicacao, em `permission_checks`.

O alcance e calculado a cada requisicao e nao e gravado.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass

from users_api.domain.authorization import PermissionScope
from users_api.domain.user_query import OfficialLinkIds

# Escopos que o users-api avalia. Nenhuma permissao `users.*` aceita `self`, `team` ou
# `managementChain` (ADR-007): concedidos por engano, nao alcancam nada.
EVALUATED_SCOPES = frozenset({PermissionScope.PROPERTY.value, PermissionScope.SECTOR.value})


def in_scope(scope: str, requester: OfficialLinkIds, target: OfficialLinkIds) -> bool:
    """Destino dentro da propria propriedade (`property`) ou do proprio setor (`sector`).

    O setor e identificado pelo par propriedade e setor do vinculo, porque o mesmo setor
    existe em varias propriedades (ADR-017), por decisao de Eduardo Kipper de 2026-10-23
    (transferencia) e de 2026-11-24 (SPEC-020, FR-012).
    """

    if scope == PermissionScope.PROPERTY.value:
        return target.property_id == requester.property_id
    if scope == PermissionScope.SECTOR.value:
        return (
            target.property_id == requester.property_id
            and target.sector_id == requester.sector_id
        )

    return False


@dataclass(frozen=True, slots=True)
class Reach:
    """Alcance de quem faz a requisicao para uma permissao.

    `unrestricted` vale para a concessao sem escopo. Quando restrito, `link` e o vinculo
    oficial de quem faz a requisicao, e `scopes`, os escopos concedidos que o servico
    avalia.
    """

    unrestricted: bool
    link: OfficialLinkIds | None = None
    scopes: frozenset[str] = frozenset()

    @classmethod
    def everything(cls) -> Reach:
        return cls(unrestricted=True)

    def covers(self, target: OfficialLinkIds | None) -> bool:
        """Se o vinculo `target` esta no alcance.

        Sem vinculo (o inativo, cuja inativacao encerra o vinculo, ou o administrador
        inicial), o alvo fica fora de qualquer escopo (SPEC-020, FR-009).
        """

        if self.unrestricted:
            return True
        if target is None or self.link is None:
            return False

        return any(in_scope(scope, self.link, target) for scope in self.scopes)

    def covers_property(self, property_id: str) -> bool:
        """Se a propriedade inteira esta no alcance, como pede `users.links.read`."""

        if self.unrestricted:
            return True
        if self.link is None:
            return False

        return (
            PermissionScope.PROPERTY.value in self.scopes
            and property_id == self.link.property_id
        )

    @property
    def sector_only(self) -> bool:
        """Alcance so do setor: o escopo `sector` sem o `property` de outro perfil."""

        return not self.unrestricted and PermissionScope.PROPERTY.value not in self.scopes


def reach_of(
    granted_scopes: Collection[str | None], link: OfficialLinkIds | None
) -> Reach | None:
    """Monta o alcance a partir dos escopos concedidos (`Principal.scopes_of`).

    Devolve `None` quando a permissao nao foi concedida, nem sem escopo nem com um
    escopo avaliado. Com escopo e sem vinculo, devolve um alcance sem `link`, que nao
    cobre nada; a aplicacao o recusa com 403.
    """

    if None in granted_scopes:
        return Reach.everything()

    scopes = frozenset(scope for scope in granted_scopes if scope in EVALUATED_SCOPES)
    if not scopes:
        return None

    return Reach(unrestricted=False, link=link, scopes=scopes)
