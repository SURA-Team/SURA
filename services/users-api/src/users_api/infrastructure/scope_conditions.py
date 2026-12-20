"""Condicao SQL do alcance do escopo sobre `user_official_links` (ADR-007, SPEC-020).

Usada pela listagem de usuarios e pela de convites, igual na pagina e no `COUNT`, para o
total bater com os itens (FR-003).
"""

from __future__ import annotations

from sqlalchemy import ColumnElement, and_, false, or_

from users_api.domain.authorization import PermissionScope
from users_api.domain.scope import Reach
from users_api.domain.user import UserStatus
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel


def reach_condition(reach: Reach) -> ColumnElement[bool]:
    """Usuarios cujo vinculo oficial esta no alcance.

    O inativo nao tem vinculo (RN-USER-82), embora os ids continuem guardados, e fica
    fora de qualquer escopo (FR-009). Os convidados entram pelo vinculo indicado no
    convite. Com `property`, a propriedade do vinculo de quem consulta; com `sector`, o
    par propriedade e setor dele (FR-012). Escopos de perfis diferentes se somam.
    """

    link = reach.link
    if link is None:
        return false()

    by_scope = []
    if PermissionScope.PROPERTY.value in reach.scopes:
        by_scope.append(UserOfficialLinkModel.property_id == link.property_id)
    if PermissionScope.SECTOR.value in reach.scopes:
        by_scope.append(
            and_(
                UserOfficialLinkModel.property_id == link.property_id,
                UserOfficialLinkModel.sector_id == link.sector_id,
            )
        )
    if not by_scope:
        return false()

    return and_(UserModel.status != UserStatus.INACTIVE.value, or_(*by_scope))
