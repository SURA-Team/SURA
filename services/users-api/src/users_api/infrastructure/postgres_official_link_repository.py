"""Leitura do vinculo oficial em `user_official_links` (SPEC-020).

A inativacao encerra o vinculo (RN-USER-82), embora os ids continuem guardados: como em
`postgres_user_directory`, o inativo volta sem vinculo.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.ports.official_link import UserOfficialLink
from users_api.domain.user import UserStatus
from users_api.domain.user_query import OfficialLinkIds
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel


class PostgresOfficialLinkRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find(self, user_id: str) -> UserOfficialLink | None:
        statement = (
            select(
                UserModel.id,
                UserModel.status,
                UserOfficialLinkModel.property_id,
                UserOfficialLinkModel.sector_id,
                UserOfficialLinkModel.job_title_id,
            )
            .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
            .where(UserModel.id == user_id)
        )

        with self._session_factory() as session:
            row = session.execute(statement).one_or_none()

        if row is None:
            return None

        found_id, status, property_id, sector_id, job_title_id = row
        if property_id is None or status == UserStatus.INACTIVE.value:
            return UserOfficialLink(user_id=found_id, link=None)

        return UserOfficialLink(
            user_id=found_id,
            link=OfficialLinkIds(property_id, sector_id, job_title_id),
        )
