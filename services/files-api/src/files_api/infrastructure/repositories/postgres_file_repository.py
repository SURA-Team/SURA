"""Repositorio PostgreSQL dos registros de arquivo."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from files_api.domain.file import FileLink, FileRecord, FileStatus
from files_api.infrastructure.database.models import FileLinkModel, FileModel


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

    def add_link(self, link: FileLink) -> None:
        key = (link.file_id, link.resource_type, link.resource_id)
        try:
            with self._session_factory.begin() as session:
                if session.get(FileLinkModel, key) is None:
                    session.add(FileLinkModel.create(link))
        except IntegrityError:
            # Duas chamadas simultaneas com o mesmo vinculo: a outra gravou primeiro, e o
            # resultado e o mesmo. Qualquer outra violacao continua sendo erro.
            with self._session_factory() as session:
                if session.get(FileLinkModel, key) is None:
                    raise

    def remove_link(self, file_id: str, resource_type: str, resource_id: str) -> bool:
        with self._session_factory.begin() as session:
            result = session.execute(
                delete(FileLinkModel).where(
                    FileLinkModel.file_id == file_id,
                    FileLinkModel.resource_type == resource_type,
                    FileLinkModel.resource_id == resource_id,
                )
            )
            return result.rowcount > 0

    def has_links(self, file_id: str) -> bool:
        with self._session_factory() as session:
            return bool(
                session.scalar(select(exists().where(FileLinkModel.file_id == file_id)))
            )

    def list_orphans(self, unlinked_before: datetime) -> list[FileRecord]:
        with self._session_factory() as session:
            models = session.scalars(
                select(FileModel)
                .where(
                    FileModel.status != FileStatus.REMOVED.value,
                    FileModel.unlinked_at < unlinked_before,
                    ~exists().where(FileLinkModel.file_id == FileModel.id),
                )
                .order_by(FileModel.unlinked_at)
            )
            return [model.to_domain() for model in models]
