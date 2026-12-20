"""Carga comum e perfis de escopo dos testes da SPEC-020.

Segue a tabela de casos de teste da spec (`specs/020-escopo-de-permissoes/contracts/
casos-de-teste-do-escopo.md`): duas propriedades, o setor `sector-reception` nas duas
(ADR-017), o `sector-kitchen` so na `property-1` e um usuario inativo, que guarda os ids
do vinculo, mas nao tem vinculo (RN-USER-82).

Perfis de quem consulta, para uma permissao:

- `SE`: a permissao sem escopo;
- `PR`: so com `property`; `ST`: so com `sector`;
- `SV`: so com escopo e sem vinculo oficial;
- `AM`: a mesma permissao com escopo num perfil e sem escopo em outro.

Quem consulta nos perfis PR, ST e AM e o `user-p1-recepcao`, com vinculo em
`property-1` / `sector-reception`.
"""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.permissions import GrantedPermission, Principal
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel

REQUESTER_ID = "user-p1-recepcao"
WITHOUT_LINK_ID = "user-sem-vinculo"

# (id, e-mail, situacao, (propriedade, setor, cargo) ou None)
SCOPE_USERS: tuple[tuple[str, str, str, tuple[str, str, str] | None], ...] = (
    ("user-p1-recepcao", "p1.recepcao@exemplo.com", "active", ("property-1", "sector-reception", "jt-recepcionista")),
    ("user-p1-cozinha", "p1.cozinha@exemplo.com", "active", ("property-1", "sector-kitchen", "jt-cozinheiro")),
    ("user-p2-recepcao", "p2.recepcao@exemplo.com", "active", ("property-2", "sector-reception", "jt-recepcionista")),
    ("user-inativo", "inativo@exemplo.com", "inactive", ("property-1", "sector-reception", "jt-recepcionista")),
)


def seed_scope_users(session_factory: sessionmaker[Session]) -> None:
    """Grava os quatro usuarios da carga comum e os vinculos deles."""

    with session_factory.begin() as session:
        for user_id, email, status, link in SCOPE_USERS:
            session.add(UserModel(id=user_id, email=email, status=status))
            session.flush()
            if link is not None:
                session.add(
                    UserOfficialLinkModel(
                        user_id=user_id,
                        property_id=link[0],
                        sector_id=link[1],
                        job_title_id=link[2],
                    )
                )


def scope_principal(profile: str, permission: str) -> Principal:
    """O `Principal` do perfil (`SE`, `PR`, `ST`, `SV` ou `AM`) para a permissao."""

    grants = {
        "SE": ((GrantedPermission(permission),), REQUESTER_ID),
        "PR": ((GrantedPermission(permission, "property"),), REQUESTER_ID),
        "ST": ((GrantedPermission(permission, "sector"),), REQUESTER_ID),
        "SV": ((GrantedPermission(permission, "property"),), WITHOUT_LINK_ID),
        "AM": (
            (GrantedPermission(permission, "property"), GrantedPermission(permission)),
            REQUESTER_ID,
        ),
    }
    permissions, user_id = grants[profile]

    return Principal(permissions, user_id=user_id)


@dataclass
class ScopeResolver:
    """Resolvedor de permissoes em que o token e o nome do perfil (`SE`, `PR`, ...)."""

    permission: str
    extra: tuple[GrantedPermission, ...] = ()

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        principal = scope_principal(access_token, self.permission)

        return Principal(principal.permissions + self.extra, user_id=principal.user_id)
