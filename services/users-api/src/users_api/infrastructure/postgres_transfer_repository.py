"""Repositorio PostgreSQL da transferencia de usuario (TASK-USER-017)."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Collection
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    InvalidFieldError,
    UserAlreadyInactiveError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.domain.transfer import (
    TRANSFERABLE_STATUSES,
    Requester,
    TransferResult,
    TransferSubject,
)
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.database import (
    RoleModel,
    UserModel,
    UserOfficialLinkHistoryModel,
    UserOfficialLinkModel,
    UserRoleModel,
)


class PostgresTransferRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def subject(self, user_id: str) -> TransferSubject | None:
        with self._session_factory() as session:
            return _subject(session, user_id)

    def requester(self, user_id: str | None) -> Requester:
        if user_id is None:
            return Requester(link=None, is_admin=False)

        with self._session_factory() as session:
            return Requester(
                link=_link(session, user_id),
                is_admin=ADMIN_ROLE_CODE in _roles(session, user_id),
            )

    def unknown_roles(self, codes: Collection[str]) -> frozenset[str]:
        if not codes:
            return frozenset()

        with self._session_factory() as session:
            known = set(session.scalars(select(RoleModel.code).where(RoleModel.code.in_(codes))))

        return frozenset(codes) - known

    def transfer(
        self,
        subject: TransferSubject,
        target: OfficialLinkIds,
        roles: frozenset[str] | None,
        actor_id: str | None,
        now: datetime,
        before_commit: Callable[[TransferResult], None],
    ) -> TransferResult:
        try:
            return self._transfer(subject, target, roles, actor_id, now, before_commit)
        except IntegrityError as exc:
            # Um perfil foi removido entre a validacao e a gravacao: a FK de `roles.code`
            # recusa, a transacao volta atras e nada muda.
            raise InvalidFieldError("roles") from exc

    def _transfer(
        self,
        subject: TransferSubject,
        target: OfficialLinkIds,
        roles: frozenset[str] | None,
        actor_id: str | None,
        now: datetime,
        before_commit: Callable[[TransferResult], None],
    ) -> TransferResult:
        with self._session_factory.begin() as session:
            # Serializa as transferencias do mesmo usuario: a segunda ve o vinculo que a
            # primeira gravou. So no PostgreSQL.
            if session.get_bind().dialect.name == "postgresql":
                session.execute(
                    select(func.pg_advisory_xact_lock(func.hashtext(f"user-transfer:{subject.user_id}")))
                )

            current = _subject(session, subject.user_id)
            if current is None:
                raise UserNotFoundError
            if current.status == UserStatus.INACTIVE:
                raise UserAlreadyInactiveError
            # Mudou entre a validacao e a gravacao (outra transferencia, inativacao ou
            # troca de perfis): nada e gravado.
            if current.status not in TRANSFERABLE_STATUSES or current != subject:
                raise UserInvalidStateError

            link = session.get(UserOfficialLinkModel, subject.user_id)
            if link is None:
                session.add(
                    UserOfficialLinkModel(
                        user_id=subject.user_id,
                        property_id=target.property_id,
                        sector_id=target.sector_id,
                        job_title_id=target.job_title_id,
                    )
                )
            else:
                session.add(
                    UserOfficialLinkHistoryModel(
                        id=str(uuid.uuid4()),
                        user_id=subject.user_id,
                        property_id=link.property_id,
                        sector_id=link.sector_id,
                        job_title_id=link.job_title_id,
                        ended_at=now,
                        ended_by=actor_id,
                    )
                )
                link.property_id = target.property_id
                link.sector_id = target.sector_id
                link.job_title_id = target.job_title_id

            if roles is not None and roles != current.roles:
                session.execute(
                    delete(UserRoleModel).where(
                        UserRoleModel.user_id == subject.user_id,
                        UserRoleModel.role_code.not_in(roles),
                    )
                )
                session.add_all(
                    UserRoleModel(user_id=subject.user_id, role_code=code)
                    for code in sorted(roles - current.roles)
                )
            session.flush()

            result = TransferResult(
                previous_link=current.link,
                previous_roles=current.roles,
                roles=roles if roles is not None else current.roles,
                ended_at=now,
            )
            before_commit(result)

            return result


def _subject(session: Session, user_id: str) -> TransferSubject | None:
    user = session.get(UserModel, user_id)
    if user is None:
        return None

    return TransferSubject(
        user_id=user.id,
        status=user.status,
        link=_link(session, user_id),
        roles=_roles(session, user_id),
    )


def _link(session: Session, user_id: str) -> OfficialLinkIds | None:
    link = session.get(UserOfficialLinkModel, user_id)
    if link is None:
        return None

    return OfficialLinkIds(link.property_id, link.sector_id, link.job_title_id)


def _roles(session: Session, user_id: str) -> frozenset[str]:
    return frozenset(
        session.scalars(select(UserRoleModel.role_code).where(UserRoleModel.user_id == user_id))
    )
