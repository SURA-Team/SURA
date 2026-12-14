"""Repositorio PostgreSQL da inativacao de usuario (TASK-USER-002)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import (
    AdminMinimumError,
    UserAlreadyInactiveError,
    UserInvalidStateError,
    UserNotFoundError,
)
from users_api.domain.authorization import ADMIN_ROLE_CODE
from users_api.domain.inactivation import (
    ADMIN_MINIMUM,
    INACTIVATABLE_STATUSES,
    InactivatedUser,
)
from users_api.domain.user import UserStatus
from users_api.infrastructure.database import (
    UserInactivationModel,
    UserModel,
    UserRoleModel,
)


class PostgresInactivationRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def check(self, user_id: str) -> bool:
        """Mesmas recusas de `start`, numa leitura sem trava e sem gravar (SPEC-013, D5)."""

        with self._session_factory() as session:
            _, pending = _validate(session, user_id)

            return pending is not None

    def start(self, user_id: str, reason: str, now: datetime) -> InactivatedUser:
        with self._session_factory.begin() as session:
            # Serializa as inativacoes, e tambem as retiradas do `admin` em
            # `replace_user_roles`, para duas reducoes de administradores simultaneas nao
            # furarem o minimo; so no PostgreSQL.
            if session.get_bind().dialect.name == "postgresql":
                session.execute(select(func.pg_advisory_xact_lock(func.hashtext("user-inactivation"))))

            user, pending = _validate(session, user_id)
            if pending is not None:
                # Repeticao de um resultado desconhecido: mesma chave, nada e alterado.
                return _snapshot(user, pending, resumed=True)

            user.status = UserStatus.INACTIVE.value
            inactivation = UserInactivationModel(
                id=str(uuid.uuid4()), user_id=user_id, reason=reason, requested_at=now
            )
            session.add(inactivation)

            return _snapshot(user, inactivation, resumed=False)

    def confirm_revocation(self, inactivation_id: str, now: datetime) -> None:
        with self._session_factory.begin() as session:
            session.execute(
                update(UserInactivationModel)
                .where(
                    UserInactivationModel.id == inactivation_id,
                    UserInactivationModel.revoked_at.is_(None),
                )
                .values(revoked_at=now)
            )


def _validate(
    session: Session, user_id: str
) -> tuple[UserModel, UserInactivationModel | None]:
    """O usuario e a inativacao pendente a retomar; ou a recusa, sem alterar nada."""

    user = session.get(UserModel, user_id)
    if user is None:
        raise UserNotFoundError

    pending = session.scalar(
        select(UserInactivationModel).where(
            UserInactivationModel.user_id == user_id,
            UserInactivationModel.revoked_at.is_(None),
        )
    )

    if user.status == UserStatus.INACTIVE:
        if pending is None:
            raise UserAlreadyInactiveError
        return user, pending

    if user.status not in INACTIVATABLE_STATUSES:
        raise UserInvalidStateError

    if (
        user.status == UserStatus.ACTIVE
        and _is_admin(session, user_id)
        and _active_admins(session) - 1 < ADMIN_MINIMUM
    ):
        raise AdminMinimumError

    return user, None


def _is_admin(session: Session, user_id: str) -> bool:
    return (
        session.get(UserRoleModel, {"user_id": user_id, "role_code": ADMIN_ROLE_CODE})
        is not None
    )


def _active_admins(session: Session) -> int:
    return session.scalar(
        select(func.count())
        .select_from(UserRoleModel)
        .join(UserModel, UserModel.id == UserRoleModel.user_id)
        .where(
            UserRoleModel.role_code == ADMIN_ROLE_CODE,
            UserModel.status == UserStatus.ACTIVE.value,
        )
    )


def _snapshot(user: UserModel, inactivation: UserInactivationModel, *, resumed: bool) -> InactivatedUser:
    return InactivatedUser(
        user_id=user.id,
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        created_at=user.created_at,
        inactivation_id=inactivation.id,
        reason=inactivation.reason,
        resumed=resumed,
    )
