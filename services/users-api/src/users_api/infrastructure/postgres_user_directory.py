"""Repositorio PostgreSQL do detalhe e da listagem de usuarios (TASK-USER-006).

So leitura. Os filtros de Estrutura usam os identificadores guardados no vinculo, sem
consultar o banco de outro servico (ADR-001).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import (
    ColumnElement,
    Select,
    and_,
    exists,
    func,
    not_,
    or_,
    select,
)
from sqlalchemy.orm import Session, aliased, sessionmaker

from users_api.domain.registration import PersonalAddress
from users_api.domain.user import UserStatus
from users_api.domain.user_query import (
    OfficialLinkIds,
    UserPage,
    UserRecord,
    UserSearch,
    UserSortField,
)
from users_api.infrastructure.database import (
    UserInactivationModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
)
from users_api.infrastructure.postgres_invitation_repository import inviter_of
from users_api.infrastructure.postgres_user_link_repository import FULL_NAME
from users_api.infrastructure.scope_conditions import reach_condition

_Inviter = aliased(UserModel)

# Convidado cujo primeiro envio nao foi concluido: ainda nao foi apresentado como criado
# e fica de fora, como no `listInvitations` (decisao de 2026-10-21).
_VISIBLE: ColumnElement[bool] = not_(
    and_(UserModel.status == UserStatus.INVITED.value, UserModel.invitation_sent_at.is_(None))
)

# Motivo da inativacao mais recente, sem repetir o usuario na juncao (TASK-USER-007).
_INACTIVATION_REASON = (
    select(UserInactivationModel.reason)
    .where(UserInactivationModel.user_id == UserModel.id)
    .order_by(UserInactivationModel.requested_at.desc())
    .limit(1)
    .correlate(UserModel)
    .scalar_subquery()
)


class PostgresUserDirectory:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, user_id: str) -> UserRecord | None:
        with self._session_factory() as session:
            row = session.execute(_rows().where(UserModel.id == user_id, _VISIBLE)).first()

        return _record(*row) if row is not None else None

    def list(self, search: UserSearch, offset: int, limit: int) -> UserPage:
        conditions = _conditions(search)
        with self._session_factory() as session:
            # Mesmo filtro e mesma juncao na contagem e na pagina, para o total bater.
            total = session.scalar(
                select(func.count())
                .select_from(UserModel)
                .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
                .where(*conditions)
            )
            rows = session.execute(
                _rows().where(*conditions).order_by(*_order(search)).offset(offset).limit(limit)
            ).all()

        return UserPage(items=tuple(_record(*row) for row in rows), total_items=total or 0)


def _rows() -> Select:
    """Usuario, vinculo, quem convidou e motivo da inativacao, sem perder quem nao tem um
    deles."""

    return (
        select(UserModel, UserOfficialLinkModel, _Inviter, _INACTIVATION_REASON)
        .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
        .outerjoin(_Inviter, _Inviter.id == UserModel.invited_by)
    )


def _conditions(search: UserSearch) -> list[ColumnElement[bool]]:
    conditions = [_VISIBLE]
    if search.statuses is None:
        # Sem o filtro de situacao, os inativos ficam de fora (RN-ORG-167).
        conditions.append(UserModel.status != UserStatus.INACTIVE.value)
    else:
        conditions.append(UserModel.status.in_(sorted(search.statuses)))

    if search.reach is not None and not search.reach.unrestricted:
        conditions.append(reach_condition(search.reach))

    if search.text is not None:
        pattern = f"%{_escape_like(search.text)}%"
        matches = [FULL_NAME.ilike(pattern, escape="\\")]
        if search.search_email:
            matches.append(UserModel.email.ilike(pattern, escape="\\"))
        conditions.append(or_(*matches))

    if search.role is not None:
        conditions.append(
            exists().where(UserRoleModel.user_id == UserModel.id, UserRoleModel.role_code == search.role)
        )

    link_filters = [
        (UserOfficialLinkModel.property_id, search.property_id),
        (UserOfficialLinkModel.sector_id, search.sector_id),
        (UserOfficialLinkModel.job_title_id, search.job_title_id),
    ]
    if any(value is not None for _, value in link_filters):
        # O inativo nao tem vinculo (RN-USER-82), embora os ids continuem guardados.
        conditions.append(UserModel.status != UserStatus.INACTIVE.value)
        conditions += [column == value for column, value in link_filters if value is not None]

    # Dias em UTC, inclusive nas duas pontas (decisao de 2026-10-21).
    if search.created_from is not None:
        conditions.append(UserModel.created_at >= _start_of(search.created_from))
    if search.created_to is not None:
        conditions.append(UserModel.created_at < _start_of(search.created_to + timedelta(days=1)))

    return conditions


def _order(search: UserSearch) -> list[ColumnElement]:
    """Ordem pedida e, no desempate, o id, para a paginacao ser estavel. Na ordem por nome,
    quem ainda nao tem nome fica no fim nos dois sentidos (decisao de 2026-10-21)."""

    if search.sort_by is UserSortField.CREATED_AT:
        column = UserModel.created_at.desc() if search.descending else UserModel.created_at.asc()
    else:
        column = (FULL_NAME.desc() if search.descending else FULL_NAME.asc()).nulls_last()

    return [column, UserModel.id.asc()]


def _escape_like(text: str) -> str:
    """`%` e `_` da busca sao texto, e nao curingas."""

    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _start_of(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=UTC)


def _record(
    user: UserModel,
    link: UserOfficialLinkModel | None,
    inviter: UserModel | None,
    inactivation_reason: str | None,
) -> UserRecord:
    status = UserStatus(user.status)
    inactive = status is UserStatus.INACTIVE
    # A inativacao encerra o vinculo (RN-USER-82), embora os ids continuem guardados.
    has_link = link is not None and not inactive

    return UserRecord(
        user_id=user.id,
        email=user.email,
        status=status,
        created_at=user.created_at,
        first_name=user.first_name,
        last_name=user.last_name,
        admission_date=user.admission_date,
        link=OfficialLinkIds(link.property_id, link.sector_id, link.job_title_id) if has_link else None,
        inviter=inviter_of(inviter),
        sent_at=user.invitation_sent_at,
        expires_at=user.invitation_expires_at,
        inactivation_reason=inactivation_reason if inactive else None,
        cpf=user.cpf,
        phone=user.phone,
        address=_address(user),
    )


def _address(user: UserModel) -> PersonalAddress | None:
    if user.address_postal_code is None:
        return None

    return PersonalAddress(
        postal_code=user.address_postal_code,
        street=user.address_street or "",
        district=user.address_district or "",
        city=user.address_city or "",
        state=user.address_state or "",
        number=user.address_number,
        complement=user.address_complement,
    )
