"""Repositorio PostgreSQL das identidades de usuario."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.user import UserIdentity
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel
from users_api.infrastructure.postgres_user_link_repository import FULL_NAME


class PostgresUserRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_by_email(self, email: str) -> UserIdentity | None:
        with self._session_factory() as session:
            model = session.scalar(select(UserModel).where(UserModel.email == email))

            return model.to_domain() if model is not None else None

    def get_by_id(self, user_id: str) -> UserIdentity | None:
        with self._session_factory() as session:
            model = session.get(UserModel, user_id)

            return model.to_domain() if model is not None else None

    def names_by_ids(self, user_ids: Sequence[str]) -> dict[str, str | None]:
        """Nome pela mesma regra do `UserLink` e dos candidatos: nulo so sem nome nenhum."""

        # O PostgreSQL recusa NUL em texto: esse identificador nao existe e fica de fora.
        wanted = [user_id for user_id in user_ids if "\x00" not in user_id]
        if not wanted:
            return {}

        with self._session_factory() as session:
            rows = session.execute(
                select(UserModel.id, FULL_NAME).where(UserModel.id.in_(wanted))
            ).all()

        return {user_id: name for user_id, name in rows}

    def official_links_by_ids(self, user_ids: Sequence[str]) -> dict[str, tuple[str, str]]:
        """Propriedade e cargo do vinculo oficial vigente (SPEC-013, research D10)."""

        wanted = [user_id for user_id in user_ids if "\x00" not in user_id]
        if not wanted:
            return {}

        with self._session_factory() as session:
            rows = session.execute(
                select(
                    UserOfficialLinkModel.user_id,
                    UserOfficialLinkModel.property_id,
                    UserOfficialLinkModel.job_title_id,
                ).where(UserOfficialLinkModel.user_id.in_(wanted))
            ).all()

        return {user_id: (property_id, job_title_id) for user_id, property_id, job_title_id in rows}
