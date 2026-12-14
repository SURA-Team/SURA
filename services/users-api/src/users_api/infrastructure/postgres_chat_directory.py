"""Repositorio PostgreSQL do diretorio de colaboradores do Chat (SPEC-022).

So leitura e so as colunas do `UserDirectoryEntry`: nunca e-mail, telefone, CPF ou
endereco. Os identificadores de propriedade, setor e cargo sao os guardados no vinculo oficial,
sem consultar o banco de Estrutura Organizacional (ADR-001).
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import ColumnElement, Row, select
from sqlalchemy.orm import Session, sessionmaker

from users_api.domain.user import UserDirectoryEntry, UserStatus
from users_api.infrastructure.database import UserModel, UserOfficialLinkModel


class PostgresChatDirectory:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_active(self, property_id: str | None = None) -> tuple[UserDirectoryEntry, ...]:
        condition = UserModel.status == UserStatus.ACTIVE.value
        if property_id is not None:
            # So o ativo tem vinculo vigente: o do inativo ja foi encerrado (RN-USER-82).
            condition = condition & (UserOfficialLinkModel.property_id == property_id)

        return self._select(condition)

    def find_by_ids(self, user_ids: Sequence[str]) -> tuple[UserDirectoryEntry, ...]:
        if not user_ids:
            return ()

        return self._select(UserModel.id.in_(list(user_ids)))

    def _select(self, condition: ColumnElement[bool]) -> tuple[UserDirectoryEntry, ...]:
        statement = (
            select(
                UserModel.id,
                UserModel.first_name,
                UserModel.last_name,
                UserModel.status,
                UserModel.photo_file_id,
                UserOfficialLinkModel.property_id,
                UserOfficialLinkModel.sector_id,
                UserOfficialLinkModel.job_title_id,
            )
            .outerjoin(UserOfficialLinkModel, UserOfficialLinkModel.user_id == UserModel.id)
            .where(condition)
        )
        with self._session_factory() as session:
            rows = session.execute(statement).all()

        return tuple(_entry(row) for row in rows)


def _entry(row: Row) -> UserDirectoryEntry:
    status = UserStatus(row.status)
    # A inativacao encerra o vinculo (RN-USER-82), embora os ids continuem guardados.
    has_link = row.property_id is not None and status is not UserStatus.INACTIVE

    return UserDirectoryEntry(
        user_id=row.id,
        # Nome completo so com nome e sobrenome, como em `User.name`.
        name=f"{row.first_name} {row.last_name}" if row.first_name and row.last_name else None,
        status=status,
        photo_file_id=row.photo_file_id,
        property_id=row.property_id if has_link else None,
        job_title_id=row.job_title_id if has_link else None,
        sector_id=row.sector_id if has_link else None,
    )
