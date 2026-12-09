"""Repositorio PostgreSQL de `lookupUsersByIds` (SPEC-013, T005 e research D10; SPEC-009, D4).

So leitura: o usuario e o vinculo oficial vigente, se houver, numa consulta so.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.user import UserLookupRecord, UserStatus
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel
from users_api.infrastructure.postgres_user_link_repository import FULL_NAME


class PostgresUserLookupRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_by_ids(self, user_ids: Sequence[str]) -> dict[str, UserLookupRecord]:
        # O PostgreSQL recusa NUL em texto: esse identificador nao existe e fica de fora.
        wanted = [user_id for user_id in user_ids if "\x00" not in user_id]
        if not wanted:
            return {}

        with self._session_factory() as session:
            rows = session.execute(
                select(
                    UserModel.id,
                    FULL_NAME,
                    UserModel.status,
                    UserOfficialLinkModel.property_id,
                    UserOfficialLinkModel.sector_id,
                    UserOfficialLinkModel.job_title_id,
                )
                .select_from(UserModel)
                .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
                .where(UserModel.id.in_(wanted))
            ).all()

        return {
            user_id: UserLookupRecord(
                user_id=user_id,
                name=name,
                status=UserStatus(status),
                property_id=property_id,
                sector_id=sector_id,
                job_title_id=job_title_id,
            )
            for user_id, name, status, property_id, sector_id, job_title_id in rows
        }
