"""Repositorio PostgreSQL dos vinculos oficiais de colaboradores (TASK-USER-003).

So leitura. Lista e contagem usam o mesmo filtro, para o total da paginacao ser igual
a contagem da propriedade (contrato de Usuarios).
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.ports.user_link_repository import UserLinkPage
from users_api.domain.user import COLLABORATOR_STATUSES, UserLink
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel

_COLLABORATOR_STATUS_VALUES = sorted(status.value for status in COLLABORATOR_STATUSES)
# Nulo so quando nao ha nome nenhum (o usuario ainda nao concluiu o autocadastro). Com so
# um dos dois campos preenchido, devolve o que existe, e nao o trata como sem nome. Tambem
# usado na busca e na ordenacao de `listUsers` (TASK-USER-006).
FULL_NAME = func.nullif(
    func.trim(
        func.coalesce(UserModel.first_name, "").concat(" ").concat(func.coalesce(UserModel.last_name, ""))
    ),
    "",
)


class PostgresUserLinkRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_by_property(self, property_id: str, offset: int, limit: int) -> UserLinkPage:
        with self._session_factory() as session:
            total = session.scalar(
                _collaborators(select(func.count()))
                .where(UserOfficialLinkModel.property_id == property_id)
            )
            rows = session.execute(
                _collaborators(select(UserModel, UserOfficialLinkModel, FULL_NAME))
                .where(UserOfficialLinkModel.property_id == property_id)
                # Por nome; os ainda sem nome por ultimo, por id (paginacao estavel).
                .order_by(FULL_NAME.asc().nulls_last(), UserModel.id)
                .offset(offset)
                .limit(limit)
            ).all()

        return UserLinkPage(
            items=tuple(
                UserLink(
                    user_id=user.id,
                    name=full_name,
                    email=user.email,
                    sector_id=link.sector_id,
                    job_title_id=link.job_title_id,
                )
                for user, link, full_name in rows
            ),
            total_items=total or 0,
        )

    def count_by_properties(self, property_ids: Sequence[str]) -> dict[str, int]:
        with self._session_factory() as session:
            rows = session.execute(
                _collaborators(select(UserOfficialLinkModel.property_id, func.count()))
                .where(UserOfficialLinkModel.property_id.in_(property_ids))
                .group_by(UserOfficialLinkModel.property_id)
            ).all()

        counts = {property_id: count for property_id, count in rows}

        return {property_id: counts.get(property_id, 0) for property_id in property_ids}


def _collaborators(statement: Select) -> Select:
    return statement.select_from(UserOfficialLinkModel).join(
        UserModel, UserModel.id == UserOfficialLinkModel.user_id
    ).where(UserModel.status.in_(_COLLABORATOR_STATUS_VALUES))
