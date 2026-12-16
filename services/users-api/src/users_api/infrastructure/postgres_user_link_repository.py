"""Repositorio PostgreSQL dos vinculos oficiais (TASK-USER-003 e TASK-USER-012).

So leitura. Lista e contagem usam o mesmo filtro, para o total da paginacao ser igual
a contagem da propriedade (contrato de Usuarios). A contagem por setor e a lista de cargos
usam o mesmo criterio de colaborador; o convite pendente usa o vinculo indicado no convite,
gravado na mesma tabela.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import ColumnElement, Integer, Row, Select, cast, func, select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.ports.user_link_repository import UserLinkPage
from users_api.domain.invitation import PENDING_INVITATION_STATUSES
from users_api.domain.user import COLLABORATOR_STATUSES, UserLink
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel

_COLLABORATOR_STATUS_VALUES = sorted(status.value for status in COLLABORATOR_STATUSES)
_PENDING_INVITATION_STATUS_VALUES = sorted(status.value for status in PENDING_INVITATION_STATUSES)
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

    def list_by_property(
        self, property_id: str, offset: int, limit: int, sector_id: str | None = None
    ) -> UserLinkPage:
        where = _in_property(property_id, sector_id)
        with self._session_factory() as session:
            total = session.scalar(_collaborators(select(func.count())).where(*where))
            rows = session.execute(
                _ordered(_collaborators(select(UserModel, UserOfficialLinkModel, FULL_NAME)))
                .where(*where)
                .offset(offset)
                .limit(limit)
            ).all()

        return UserLinkPage(items=_links(rows), total_items=total or 0)

    def list_named_by_property(
        self, property_id: str, sector_id: str | None = None
    ) -> tuple[UserLink, ...]:
        with self._session_factory() as session:
            rows = session.execute(
                _ordered(_collaborators(select(UserModel, UserOfficialLinkModel, FULL_NAME)))
                .where(*_in_property(property_id, sector_id), FULL_NAME.is_not(None))
            ).all()

        return _links(rows)

    def count_by_properties(self, property_ids: Sequence[str]) -> dict[str, int]:
        with self._session_factory() as session:
            rows = session.execute(
                _collaborators(select(UserOfficialLinkModel.property_id, func.count()))
                .where(UserOfficialLinkModel.property_id.in_(property_ids))
                .group_by(UserOfficialLinkModel.property_id)
            ).all()

        counts = {property_id: count for property_id, count in rows}

        return {property_id: counts.get(property_id, 0) for property_id in property_ids}

    def count_by_sectors_and_properties(
        self, sector_ids: Sequence[str], property_ids: Sequence[str]
    ) -> dict[tuple[str, str], tuple[int, int]]:
        collaborator = UserModel.status.in_(_COLLABORATOR_STATUS_VALUES)
        pending = UserModel.status.in_(_PENDING_INVITATION_STATUS_VALUES)

        with self._session_factory() as session:
            rows = session.execute(
                select(
                    UserOfficialLinkModel.sector_id,
                    UserOfficialLinkModel.property_id,
                    func.sum(cast(collaborator, Integer)),
                    func.sum(cast(pending, Integer)),
                )
                .select_from(UserOfficialLinkModel)
                .join(UserModel, UserModel.id == UserOfficialLinkModel.user_id)
                .where(
                    UserOfficialLinkModel.sector_id.in_(sector_ids),
                    UserOfficialLinkModel.property_id.in_(property_ids),
                    collaborator | pending,
                )
                .group_by(UserOfficialLinkModel.sector_id, UserOfficialLinkModel.property_id)
            ).all()

        return {
            (sector_id, property_id): (int(linked), int(invited))
            for sector_id, property_id, linked, invited in rows
        }

    def job_titles_by_properties(
        self, property_ids: Sequence[str]
    ) -> dict[str, tuple[str, ...]]:
        with self._session_factory() as session:
            rows = session.execute(
                _collaborators(
                    select(UserOfficialLinkModel.property_id, UserOfficialLinkModel.job_title_id)
                )
                .where(UserOfficialLinkModel.property_id.in_(property_ids))
                .distinct()
            ).all()

        job_titles: dict[str, list[str]] = {}
        for property_id, job_title_id in rows:
            job_titles.setdefault(property_id, []).append(job_title_id)

        # Ordenado aqui, e nao no banco, para a ordem nao depender da collation do PostgreSQL.
        return {property_id: tuple(sorted(ids)) for property_id, ids in job_titles.items()}


def _in_property(property_id: str, sector_id: str | None) -> list[ColumnElement[bool]]:
    conditions = [UserOfficialLinkModel.property_id == property_id]
    if sector_id is not None:
        conditions.append(UserOfficialLinkModel.sector_id == sector_id)

    return conditions


def _ordered(statement: Select) -> Select:
    # Por nome; os ainda sem nome por ultimo, por id (paginacao estavel).
    return statement.order_by(FULL_NAME.asc().nulls_last(), UserModel.id)


def _links(rows: Sequence[Row]) -> tuple[UserLink, ...]:
    return tuple(
        UserLink(
            user_id=user.id,
            name=full_name,
            email=user.email,
            sector_id=link.sector_id,
            job_title_id=link.job_title_id,
        )
        for user, link, full_name in rows
    )


def _collaborators(statement: Select) -> Select:
    return statement.select_from(UserOfficialLinkModel).join(
        UserModel, UserModel.id == UserOfficialLinkModel.user_id
    ).where(UserModel.status.in_(_COLLABORATOR_STATUS_VALUES))
