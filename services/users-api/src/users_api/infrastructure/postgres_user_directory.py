"""Repositorio PostgreSQL do detalhe e da listagem de usuarios (TASK-USER-006).

So leitura. Os filtros de Estrutura usam os identificadores guardados no vinculo, sem
consultar o banco de outro servico (ADR-001).
"""

from __future__ import annotations

from sqlalchemy import ColumnElement, Select, and_, not_, select
from sqlalchemy.orm import Session, aliased, sessionmaker

from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds, UserRecord
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel
from users_api.infrastructure.postgres_invitation_repository import inviter_of

_Inviter = aliased(UserModel)

# Convidado cujo primeiro envio nao foi concluido: ainda nao foi apresentado como criado
# e fica de fora, como no `listInvitations` (decisao de 2026-10-21).
_VISIBLE: ColumnElement[bool] = not_(
    and_(UserModel.status == UserStatus.INVITED.value, UserModel.invitation_sent_at.is_(None))
)


class PostgresUserDirectory:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, user_id: str) -> UserRecord | None:
        with self._session_factory() as session:
            row = session.execute(_rows().where(UserModel.id == user_id, _VISIBLE)).first()

        return _record(*row) if row is not None else None


def _rows() -> Select:
    """Usuario, vinculo e quem convidou, sem perder quem nao tem um deles."""

    return (
        select(UserModel, UserOfficialLinkModel, _Inviter)
        .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
        .outerjoin(_Inviter, _Inviter.id == UserModel.invited_by)
    )


def _record(
    user: UserModel, link: UserOfficialLinkModel | None, inviter: UserModel | None
) -> UserRecord:
    status = UserStatus(user.status)
    # A inativacao encerra o vinculo (RN-USER-82), embora os ids continuem guardados.
    has_link = link is not None and status is not UserStatus.INACTIVE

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
    )
