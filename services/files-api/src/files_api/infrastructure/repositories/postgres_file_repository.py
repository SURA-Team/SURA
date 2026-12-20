"""Repositorio PostgreSQL dos registros de arquivo."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from sqlalchemy import and_, delete, exists, func, or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from files_api.application.ports.file_repository import (
    BatchFile,
    FilePage,
    FileSearch,
    FileSortBy,
    FolderFilter,
    UploaderPage,
)
from files_api.application.ports.notification_outbox import TransitionNotifications
from files_api.application.ports.visibility import VisibilityScope
from files_api.domain.file import (
    PROFILE_LINK_TYPE,
    FileLink,
    FilePurpose,
    FileRecord,
    FileStatus,
)
from files_api.infrastructure.database.models import FileLinkModel, FileModel
from files_api.infrastructure.repositories.postgres_notification_outbox import (
    stage_notification,
)
from files_api.infrastructure.repositories.visibility_sql import file_visible


class PostgresFileRepository:
    """Persistencia SQLAlchemy sincrona dos registros de arquivo.

    Vincular, desvincular, remover orfao e as transicoes da quarentena bloqueiam a
    linha do arquivo (`SELECT ... FOR UPDATE`) antes de qualquer outra coisa. Assim
    as operacoes se enfileiram por arquivo, sempre na mesma ordem de bloqueio, e a
    rotina de orfaos nao cruza com um vinculo ou um resultado de varredura.

    Com `notifications`, a transicao grava na mesma transacao o pedido de envio dos
    avisos da mudanca (`notification_outbox`, SPEC-040, D3 e D17).
    """

    def __init__(
        self,
        session_factory: sessionmaker[Session],
        notifications: TransitionNotifications | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._notifications = notifications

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

    def search(self, query: FileSearch) -> FilePage:
        conditions = _search_conditions(query)

        with self._session_factory() as session:
            total_items = (
                session.scalar(select(func.count()).select_from(FileModel).where(*conditions))
                or 0
            )
            models = session.scalars(
                select(FileModel)
                .where(*conditions)
                .order_by(*_search_order(query))
                .offset(query.offset)
                .limit(query.limit)
            ).all()

            return FilePage(
                items=tuple(model.to_domain() for model in models),
                total_items=total_items,
            )

    def get_batch(self, file_ids: Sequence[str], link_type: str) -> dict[str, BatchFile]:
        # O vinculo vem na mesma consulta: o lote inteiro e uma ida ao banco (R9).
        linked = (
            exists()
            .where(
                FileLinkModel.file_id == FileModel.id,
                FileLinkModel.resource_type == link_type,
            )
            .label("linked")
        )
        with self._session_factory() as session:
            rows = session.execute(
                select(FileModel, linked).where(FileModel.id.in_(list(file_ids)))
            )
            return {
                model.id: BatchFile(record=model.to_domain(), linked=bool(is_linked))
                for model, is_linked in rows
            }

    def list_uploaders(
        self,
        status: FileStatus,
        purpose: FilePurpose,
        offset: int,
        limit: int,
        visibility: VisibilityScope | None = None,
    ) -> UploaderPage:
        # Igualdade em `status` e `purpose`: o agrupamento usa `ix_files_uploaders` (R7).
        conditions = (
            FileModel.status == status.value,
            FileModel.purpose == purpose.value,
            file_visible(visibility),
        )

        with self._session_factory() as session:
            total_items = (
                session.scalar(
                    select(func.count(FileModel.uploaded_by_id.distinct())).where(*conditions)
                )
                or 0
            )
            user_ids = session.scalars(
                select(FileModel.uploaded_by_id)
                .where(*conditions)
                .group_by(FileModel.uploaded_by_id)
                .order_by(func.max(FileModel.uploaded_at).desc(), FileModel.uploaded_by_id)
                .offset(offset)
                .limit(limit)
            ).all()

            return UploaderPage(user_ids=tuple(user_ids), total_items=total_items)

    def add_link(self, link: FileLink) -> bool:
        with self._session_factory.begin() as session:
            model = _lock_file(session, link.file_id)
            if model is None or model.status == FileStatus.REMOVED.value:
                return False

            # Com a linha do arquivo bloqueada, duas chamadas com o mesmo vinculo se
            # enfileiram: a segunda ja encontra o vinculo gravado.
            key = (link.file_id, link.resource_type, link.resource_id)
            if session.get(FileLinkModel, key) is None:
                session.add(FileLinkModel.create(link))
            return True

    def remove_link(
        self,
        file_id: str,
        resource_type: str,
        resource_id: str,
        unlinked_at: datetime,
    ) -> bool:
        with self._session_factory.begin() as session:
            if _lock_file(session, file_id) is None:
                return False

            result = session.execute(
                delete(FileLinkModel).where(
                    FileLinkModel.file_id == file_id,
                    FileLinkModel.resource_type == resource_type,
                    FileLinkModel.resource_id == resource_id,
                )
            )
            if result.rowcount == 0:
                return False

            # So a janela do orfao muda: situacao, tipo e tamanho ficam como estao no
            # banco, e nao como estavam numa leitura anterior.
            session.execute(
                update(FileModel)
                .where(FileModel.id == file_id)
                .values(unlinked_at=unlinked_at, updated_at=unlinked_at)
                .execution_options(synchronize_session=False)
            )
            return True

    def has_links(self, file_id: str) -> bool:
        with self._session_factory() as session:
            return bool(
                session.scalar(select(exists().where(FileLinkModel.file_id == file_id)))
            )

    def list_orphans(self, unlinked_before: datetime) -> list[FileRecord]:
        with self._session_factory() as session:
            models = session.scalars(
                select(FileModel)
                .where(*_orphan_conditions(unlinked_before))
                .order_by(FileModel.unlinked_at)
            )
            return [model.to_domain() for model in models]

    def list_awaiting_verification(self) -> list[FileRecord]:
        with self._session_factory() as session:
            models = session.scalars(
                select(FileModel)
                .where(
                    FileModel.status == FileStatus.QUARANTINED.value,
                    FileModel.scan_requested_at.is_(None),
                )
                .order_by(FileModel.uploaded_at)
            )
            return [model.to_domain() for model in models]

    def list_scan_expired(self, requested_before: datetime) -> list[FileRecord]:
        with self._session_factory() as session:
            models = session.scalars(
                select(FileModel)
                .where(
                    FileModel.status == FileStatus.QUARANTINED.value,
                    FileModel.scan_requested_at < requested_before,
                )
                .order_by(FileModel.scan_requested_at)
            )
            return [model.to_domain() for model in models]

    def transition(
        self,
        file_id: str,
        decide: Callable[[FileRecord], FileRecord | None],
    ) -> FileRecord | None:
        with self._session_factory.begin() as session:
            # A decisao parte do registro como esta no banco, com a linha bloqueada:
            # o resultado da varredura e a rotina do prazo nao se cruzam.
            model = _lock_file(session, file_id)
            if model is None:
                return None
            previous = model.to_domain()
            updated = decide(previous)
            if updated is None:
                return None
            model.update_from_domain(updated)
            if self._notifications is not None:
                # Na mesma transacao: o aviso existe se, e so se, a mudanca existe. O
                # vinculo da foto de perfil e lido com a linha do arquivo bloqueada (D18).
                events = self._notifications(
                    previous,
                    updated,
                    lambda: _has_link(session, file_id, PROFILE_LINK_TYPE),
                )
                for event in events:
                    stage_notification(session, event, updated.updated_at)
            return updated

    def remove_orphan(
        self,
        file_id: str,
        unlinked_before: datetime,
        removed_at: datetime,
        delete_content: Callable[[str], None],
    ) -> bool:
        with self._session_factory.begin() as session:
            # Primeiro o bloqueio, depois a conferencia: no READ COMMITTED cada comando
            # enxerga o que foi confirmado antes dele, entao a consulta dos vinculos,
            # feita ja com a linha bloqueada, ve um vinculo que acabou de ser gravado.
            model = _lock_file(session, file_id)
            if model is None:
                return False
            has_links = bool(
                session.scalar(select(exists().where(FileLinkModel.file_id == file_id)))
            )
            if not model.to_domain().is_orphan(unlinked_before, has_links):
                return False

            # O objeto e apagado com a linha ainda bloqueada. Se o armazenamento falhar,
            # a excecao desfaz a transacao e o registro continua como estava, para a
            # proxima execucao.
            delete_content(model.storage_key)
            model.status = FileStatus.REMOVED.value
            model.updated_at = removed_at
            return True


def _has_link(session: Session, file_id: str, resource_type: str) -> bool:
    return bool(
        session.scalar(
            select(
                exists().where(
                    FileLinkModel.file_id == file_id,
                    FileLinkModel.resource_type == resource_type,
                )
            )
        )
    )


def _lock_file(session: Session, file_id: str) -> FileModel | None:
    return session.scalar(select(FileModel).where(FileModel.id == file_id).with_for_update())


def _ensure_aware(value: datetime) -> datetime:
    # O SQLite dos testes devolve datas sem fuso; o PostgreSQL devolve em UTC.
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _search_conditions(query: FileSearch) -> list:
    conditions = [FileModel.status == query.status.value]

    if query.excluded_purposes:
        conditions.append(
            FileModel.purpose.not_in([purpose.value for purpose in query.excluded_purposes])
        )
    if query.search_text is not None:
        conditions.append(
            FileModel.name.ilike(f"%{_escape_like(query.search_text)}%", escape="\\")
        )
    if query.content_type is not None:
        conditions.append(FileModel.content_type == query.content_type.value)
    if query.uploaded_by_id is not None:
        conditions.append(FileModel.uploaded_by_id == query.uploaded_by_id)
    if query.uploaded_from is not None:
        conditions.append(FileModel.uploaded_at >= query.uploaded_from.astimezone(UTC))
    if query.uploaded_to is not None:
        conditions.append(FileModel.uploaded_at < query.uploaded_to.astimezone(UTC))

    # SPEC-002: o alcance nas pastas e a visibilidade pela regra de acesso (ADR-054, item 9).
    if query.folder_filter is FolderFilter.WITHOUT_FOLDER:
        conditions.append(FileModel.folder_id.is_(None))
    elif query.folder_filter is FolderFilter.IN_FOLDER:
        conditions.append(FileModel.folder_id == query.folder_id)
    conditions.append(file_visible(query.visibility))

    return conditions


def _search_order(query: FileSearch) -> tuple:
    if query.sort_by is FileSortBy.NAME:
        column = func.lower(FileModel.name)
    else:
        column = FileModel.uploaded_at

    primary = column.desc() if query.descending else column.asc()
    tie_breaker = FileModel.id.desc() if query.descending else FileModel.id.asc()

    # Sem nome, o arquivo fica por ultimo nos dois sentidos, como no repositorio em
    # memoria.
    return (primary.nulls_last(), tie_breaker)


def _escape_like(text: str) -> str:
    """Trata `%`, `_` e a barra do texto buscado como caracteres comuns."""

    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _orphan_conditions(unlinked_before: datetime) -> tuple:
    """Mesma regra de `FileRecord.is_orphan` (D1 da SPEC-001).

    Foto e anexo: sem vinculo ha mais de 24 horas. Biblioteca (`general`): so o registro
    em quarentena, sem verificacao pedida e criado ha mais de 24 horas.
    """

    general = FilePurpose.GENERAL.value
    return (
        FileModel.status != FileStatus.REMOVED.value,
        or_(
            and_(
                FileModel.purpose != general,
                FileModel.unlinked_at < unlinked_before,
                ~exists().where(FileLinkModel.file_id == FileModel.id),
            ),
            and_(
                FileModel.purpose == general,
                FileModel.status == FileStatus.QUARANTINED.value,
                FileModel.scan_requested_at.is_(None),
                FileModel.uploaded_at < unlinked_before,
            ),
        ),
    )
