"""Repositorio PostgreSQL dos registros de arquivo."""

from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker

from files_api.domain.file import FileRecord
from files_api.infrastructure.database.models import FileModel


class PostgresFileRepository:
    """Persistencia SQLAlchemy sincrona dos registros de arquivo."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def save(self, record: FileRecord) -> None:
        with self._session_factory.begin() as session:
            model = session.get(FileModel, record.file_id)
            if model is None:
                session.add(FileModel.create(record))
            else:
                model.update_from_domain(record)

    def get_by_id(self, file_id: str) -> FileRecord | None:
        with self._session_factory() as session:
            model = session.get(FileModel, file_id)
            return model.to_domain() if model is not None else None
