"""Repositorio PostgreSQL dos vinculos oficiais (TASK-USER-003 e TASK-USER-012).

So leitura. Lista e contagem usam o mesmo filtro, para o total da paginacao ser igual
a contagem da propriedade (contrato de Usuarios). A contagem por setor e a lista de cargos
usam o mesmo criterio de colaborador; o convite pendente usa o vinculo indicado no convite,
gravado na mesma tabela. A contagem por alvo (`count_by_targets`) usa `target_condition`, o
filtro que serve tambem ao cancelamento em lote dos convites (SPEC-010, D3 e D4).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from sqlalchemy import (
    ColumnElement,
    Integer,
    Row,
    Select,
    and_,
    cast,
    func,
    or_,
    select,
)
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.ports.user_link_repository import UserLinkPage
from users_api.domain.invitation import PENDING_INVITATION_STATUSES
from users_api.domain.invitation_target import InvitationTarget
from users_api.domain.scope import Reach
from users_api.domain.user import (
    COLLABORATOR_STATUSES,
    JobTitleLinkCount,
    UserLink,
    UserPreview,
)
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel
from users_api.infrastructure.scope_conditions import reach_condition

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

    def count_by_properties(self, property_ids: Sequence[str]) -> dict[str, tuple[int, int]]:
        with self._session_factory() as session:
            rows = session.execute(
                _counts_by(UserOfficialLinkModel.property_id).where(
                    UserOfficialLinkModel.property_id.in_(property_ids)
                )
            ).all()

        counts = {property_id: (linked, pending) for property_id, linked, pending in rows}

        return {property_id: counts.get(property_id, (0, 0)) for property_id in property_ids}

    def count_by_targets(self, targets: Sequence[InvitationTarget]) -> list[tuple[int, int]]:
        if not targets:
            return []

        with self._session_factory() as session:
            rows = session.execute(
                _counts_by(
                    UserOfficialLinkModel.property_id,
                    UserOfficialLinkModel.sector_id,
                    UserOfficialLinkModel.job_title_id,
                ).where(or_(*(target_condition(target) for target in targets)))
            ).all()

        groups = [
            (OfficialLinkIds(property_id, sector_id, job_title_id), linked, pending)
            for property_id, sector_id, job_title_id, linked, pending in rows
        ]

        return [
            (
                sum(linked for link, linked, _ in groups if target.matches(link)),
                sum(pending for link, _, pending in groups if target.matches(link)),
            )
            for target in targets
        ]

    def count_by_sectors_and_properties(
        self, sector_ids: Sequence[str], property_ids: Sequence[str]
    ) -> dict[tuple[str, str], tuple[int, int]]:
        with self._session_factory() as session:
            rows = session.execute(
                _counts_by(
                    UserOfficialLinkModel.sector_id, UserOfficialLinkModel.property_id
                ).where(
                    UserOfficialLinkModel.sector_id.in_(sector_ids),
                    UserOfficialLinkModel.property_id.in_(property_ids),
                )
            ).all()

        return {
            (sector_id, property_id): (linked, pending)
            for sector_id, property_id, linked, pending in rows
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

    def count_by_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> dict[str, JobTitleLinkCount]:
        statement = _collaborators(
            select(
                UserOfficialLinkModel.job_title_id,
                func.count(),
                func.count(UserOfficialLinkModel.property_id.distinct()),
            )
        ).where(UserOfficialLinkModel.job_title_id.in_(job_title_ids))
        if sector_id is not None:
            statement = statement.where(UserOfficialLinkModel.sector_id == sector_id)

        with self._session_factory() as session:
            rows = session.execute(
                statement.group_by(UserOfficialLinkModel.job_title_id)
            ).all()

        return {
            job_title_id: JobTitleLinkCount(linked, properties)
            for job_title_id, linked, properties in rows
        }

    def preview_by_properties(
        self, property_ids: Sequence[str], limit: int, reach: Reach
    ) -> dict[str, tuple[UserPreview, ...]]:
        # Uma consulta so para a pagina inteira: numera os colaboradores de cada propriedade.
        position = (
            func.row_number()
            .over(
                partition_by=UserOfficialLinkModel.property_id,
                order_by=(FULL_NAME.asc(), UserModel.id),
            )
            .label("position")
        )
        ranked = (
            _collaborators(
                select(
                    UserModel.id.label("user_id"),
                    FULL_NAME.label("name"),
                    UserOfficialLinkModel.property_id.label("property_id"),
                    position,
                )
            )
            .where(
                UserOfficialLinkModel.property_id.in_(property_ids),
                FULL_NAME.is_not(None),
                *_within(reach),
            )
            .subquery()
        )

        with self._session_factory() as session:
            rows = session.execute(
                select(ranked.c.user_id, ranked.c.name, ranked.c.property_id)
                .where(ranked.c.position <= limit)
                .order_by(ranked.c.property_id, ranked.c.position)
            ).all()

        previews: dict[str, list[UserPreview]] = {}
        for user_id, name, property_id in rows:
            previews.setdefault(property_id, []).append(UserPreview(user_id, name, property_id))

        return {property_id: tuple(users) for property_id, users in previews.items()}

    def preview_by_job_title(
        self, job_title_id: str, limit: int, reach: Reach
    ) -> tuple[UserPreview, ...]:
        with self._session_factory() as session:
            rows = session.execute(
                _ordered(
                    _collaborators(
                        select(UserModel.id, FULL_NAME, UserOfficialLinkModel.property_id)
                    )
                )
                .where(
                    UserOfficialLinkModel.job_title_id == job_title_id,
                    FULL_NAME.is_not(None),
                    *_within(reach),
                )
                .limit(limit)
            ).all()

        return tuple(UserPreview(user_id, name, property_id) for user_id, name, property_id in rows)


def target_condition(target: InvitationTarget) -> ColumnElement[bool]:
    """`InvitationTarget.matches` em SQL, sobre o vinculo oficial."""

    conditions: list[ColumnElement[bool]] = []
    if target.property_ids is not None:
        conditions.append(UserOfficialLinkModel.property_id.in_(sorted(target.property_ids)))
    if target.sector_id is not None:
        conditions.append(UserOfficialLinkModel.sector_id == target.sector_id)
    if target.job_title_id is not None:
        conditions.append(UserOfficialLinkModel.job_title_id == target.job_title_id)

    return and_(*conditions)


def _counts_by(*columns: Any) -> Select:
    """Colaboradores e convites pendentes agrupados pelas colunas do vinculo."""

    collaborator = UserModel.status.in_(_COLLABORATOR_STATUS_VALUES)
    pending = UserModel.status.in_(_PENDING_INVITATION_STATUS_VALUES)

    return (
        select(
            *columns,
            func.sum(cast(collaborator, Integer)),
            func.sum(cast(pending, Integer)),
        )
        .select_from(UserOfficialLinkModel)
        .join(UserModel, UserModel.id == UserOfficialLinkModel.user_id)
        .where(collaborator | pending)
        .group_by(*columns)
    )


def _in_property(property_id: str, sector_id: str | None) -> list[ColumnElement[bool]]:
    conditions = [UserOfficialLinkModel.property_id == property_id]
    if sector_id is not None:
        conditions.append(UserOfficialLinkModel.sector_id == sector_id)

    return conditions


def _within(reach: Reach) -> list[ColumnElement[bool]]:
    return [] if reach.unrestricted else [reach_condition(reach)]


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
