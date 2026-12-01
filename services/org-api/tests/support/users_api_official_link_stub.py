"""Stub de `getUserOfficialLink` e perfis de escopo dos testes da SPEC-020.

Segue a tabela de casos de teste da spec: quem consulta nos perfis PR e AM tem vinculo em
`property-1` / `sector-reception`; no perfil SV, nao tem vinculo.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from org_api.application.ports.official_link import (
    OfficialLink,
    OfficialLinkUnavailableError,
)
from org_api.domain.permissions import GrantedPermission, Principal

REQUESTER_ID = "user-p1-recepcao"
WITHOUT_LINK_ID = "user-sem-vinculo"
REQUESTER_LINK = OfficialLink("property-1", "sector-reception", "jt-recepcionista")


@dataclass
class OfficialLinkStub:
    """Implementa o port OfficialLinkReader com vinculos fixos."""

    links: dict[str, OfficialLink | None] = field(
        default_factory=lambda: {REQUESTER_ID: REQUESTER_LINK, WITHOUT_LINK_ID: None}
    )
    unavailable: bool = False
    calls: list[str] = field(default_factory=list)

    def official_link(self, user_id: str) -> OfficialLink | None:
        self.calls.append(user_id)
        if self.unavailable:
            raise OfficialLinkUnavailableError
        return self.links.get(user_id)


def scope_principal(
    profile: str, permission: str, extra: tuple[GrantedPermission, ...] = ()
) -> Principal:
    """O `Principal` do perfil (`SE`, `PR`, `SV` ou `AM`) para a permissao."""

    grants = {
        "SE": ((GrantedPermission(permission),), REQUESTER_ID),
        "PR": ((GrantedPermission(permission, "property"),), REQUESTER_ID),
        "SV": ((GrantedPermission(permission, "property"),), WITHOUT_LINK_ID),
        "AM": (
            (GrantedPermission(permission, "property"), GrantedPermission(permission)),
            REQUESTER_ID,
        ),
    }
    permissions, user_id = grants[profile]

    return Principal(user_id=user_id, permissions=permissions + extra)
