"""Repositorio PostgreSQL das pastas, concessoes, emergencias e historico (SPEC-002).

As alteracoes que dependem do estado atual bloqueiam a linha da pasta, ou do arquivo,
antes de conferir (`SELECT ... FOR UPDATE`): excluir a pasta vazia e enviar um arquivo
para ela se enfileiram (pesquisa, R8), assim como duas concessoes iguais ao mesmo tempo.
O historico funcional entra na mesma transacao da alteracao (ADR-029).
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, exists, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased, sessionmaker
from sura_common.notifications import NotificationEvent

from files_api.application.errors import (
    AccessGrantAlreadyExistsError,
    EmergencyAccessAlreadyOpenError,
    FolderNameAlreadyExistsError,
)
from files_api.application.ports.folder_repository import (
    DecideAccessMode,
    FileAccessModeChange,
    FolderDeletion,
    FolderListItem,
    FolderListQuery,
    FolderPage,
)
from files_api.domain.access import AccessGrant, GrantType
from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.file import FileRecord, FileStatus
from files_api.domain.folder import Folder, FolderHistoryEntry, folder_name_key
from files_api.infrastructure.database.models import (
    AccessGrantModel,
    EmergencyAccessModel,
    FileModel,
    FolderHistoryModel,
    FolderModel,
)
from files_api.infrastructure.repositories.postgres_notification_outbox import (
    stage_notification,
)
from files_api.infrastructure.repositories.visibility_sql import (
    folder_visible,
    with_subfolders,
)


class PostgresFolderRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    # --- Pastas ---

    def get_folder(self, folder_id: str) -> Folder | None:
        with self._session_factory() as session:
            model = session.get(FolderModel, folder_id)
            if model is None or model.deleted_at is not None:
                return None
            return model.to_domain()

    def list_subfolder_ids(self, folder_id: str) -> frozenset[str]:
        with self._session_factory() as session:
            tree = with_subfolders(select(FolderModel.id).where(FolderModel.id == folder_id))
            ids = session.scalars(select(tree.c.id).where(tree.c.id != folder_id))
            return frozenset(ids)

    def list_folders(self, query: FolderListQuery) -> FolderPage:
        visible = folder_visible(FolderModel, query.scope)
        locked_roots = query.include_locked_roots and query.parent_id is None
        conditions = [
            FolderModel.deleted_at.is_(None),
            or_(visible, FolderModel.parent_id.is_(None)) if locked_roots else visible,
        ]
        if query.search_text is not None:
            conditions.append(
                FolderModel.name.ilike(f"%{_escape_like(query.search_text)}%", escape="\\")
            )
        if query.parent_id is not None:
            conditions.append(FolderModel.parent_id == query.parent_id)
        else:
            # Inicio de Arquivos: a raiz e as pastas acessiveis cuja pasta-mae a pessoa
            # nao acessa (`sharedWithoutParent`, `DEC-081` q1).
            parent = aliased(FolderModel)
            conditions.append(
                or_(
                    FolderModel.parent_id.is_(None),
                    ~exists(
                        select(parent.id).where(
                            parent.id == FolderModel.parent_id,
                            parent.deleted_at.is_(None),
                            folder_visible(parent, query.scope),
                        )
                    ),
                )
            )

        with self._session_factory() as session:
            total = (
                session.scalar(select(func.count()).select_from(FolderModel).where(*conditions))
                or 0
            )
            rows = session.execute(
                select(FolderModel, visible.label("visible"))
                .where(*conditions)
                .order_by(func.lower(FolderModel.name), FolderModel.id)
                .offset(query.offset)
                .limit(query.limit)
            ).all()
            items = tuple(
                FolderListItem(
                    model.to_domain(),
                    shared_without_parent=query.parent_id is None and model.parent_id is not None,
                    content_locked=not accessible,
                )
                for model, accessible in rows
            )
            return FolderPage(items=items, total_items=total)

    def create_folder(self, folder: Folder, history: FolderHistoryEntry) -> None:
        try:
            with self._session_factory.begin() as session:
                _ensure_unique_name(session, folder)
                session.add(FolderModel.create(folder))
                session.flush()
                session.add(FolderHistoryModel.create(history))
        except IntegrityError as error:
            # Duas criacoes ao mesmo tempo: o indice unico decide (pesquisa, R7).
            raise FolderNameAlreadyExistsError from error

    def rename_folder(self, folder: Folder, history: FolderHistoryEntry) -> None:
        try:
            with self._session_factory.begin() as session:
                model = _lock_folder(session, folder.folder_id)
                if model is None:
                    return
                _ensure_unique_name(session, folder)
                model.update_from_domain(folder)
                session.add(FolderHistoryModel.create(history))
        except IntegrityError as error:
            raise FolderNameAlreadyExistsError from error

    def delete_folder(
        self,
        folder_id: str,
        deleted_by_id: str,
        now: datetime,
        history: FolderHistoryEntry,
    ) -> FolderDeletion:
        with self._session_factory.begin() as session:
            model = _lock_folder(session, folder_id)
            if model is None:
                return FolderDeletion(deleted=False)
            has_subfolders = bool(
                session.scalar(
                    select(
                        exists().where(
                            FolderModel.parent_id == folder_id, FolderModel.deleted_at.is_(None)
                        )
                    )
                )
            )
            has_files = bool(
                session.scalar(
                    select(
                        exists().where(
                            FileModel.folder_id == folder_id,
                            FileModel.status != FileStatus.REMOVED.value,
                        )
                    )
                )
            )
            if has_subfolders or has_files:
                return FolderDeletion(
                    deleted=False, has_files=has_files, has_subfolders=has_subfolders
                )

            model.update_from_domain(model.to_domain().deleted(deleted_by_id, now))
            revoked = []
            for grant in session.scalars(
                select(AccessGrantModel).where(
                    AccessGrantModel.folder_id == folder_id, AccessGrantModel.revoked_at.is_(None)
                )
            ):
                grant.revoked_at = now
                grant.revoked_by_id = deleted_by_id
                revoked.append(grant.to_domain())
            session.add(FolderHistoryModel.create(history))
            return FolderDeletion(deleted=True, revoked_grants=tuple(revoked))

    def save_file_in_folder(self, record: FileRecord) -> bool:
        if record.folder_id is None:
            return False
        with self._session_factory.begin() as session:
            if _lock_folder(session, record.folder_id) is None:
                return False
            session.add(FileModel.create(record))
            return True

    # --- Concessoes ---

    def list_grants(
        self,
        folder_id: str | None = None,
        file_id: str | None = None,
    ) -> tuple[AccessGrant, ...]:
        if folder_id is None and file_id is None:
            return ()
        conditions = [AccessGrantModel.revoked_at.is_(None)]
        if folder_id is not None:
            conditions.append(AccessGrantModel.folder_id == folder_id)
        if file_id is not None:
            conditions.append(AccessGrantModel.file_id == file_id)
        with self._session_factory() as session:
            return _grants(session, conditions)

    def get_grant(self, grant_id: str) -> AccessGrant | None:
        with self._session_factory() as session:
            model = session.get(AccessGrantModel, grant_id)
            return model.to_domain() if model is not None else None

    def add_grant(
        self,
        grant: AccessGrant,
        history: FolderHistoryEntry | None,
        now: datetime,
    ) -> None:
        try:
            with self._session_factory.begin() as session:
                # A pasta, ou o arquivo, bloqueada enfileira duas concessoes iguais.
                if grant.folder_id is not None:
                    _lock_folder(session, grant.folder_id)
                else:
                    session.scalar(
                        select(FileModel).where(FileModel.id == grant.file_id).with_for_update()
                    )
                if _has_active_same_target(session, grant, now):
                    raise AccessGrantAlreadyExistsError
                session.add(AccessGrantModel.create(grant))
                if history is not None:
                    session.flush()
                    session.add(FolderHistoryModel.create(history))
        except IntegrityError as error:
            raise AccessGrantAlreadyExistsError from error

    def revoke_grant(self, grant: AccessGrant, history: FolderHistoryEntry | None) -> bool:
        with self._session_factory.begin() as session:
            model = session.scalar(
                select(AccessGrantModel)
                .where(AccessGrantModel.id == grant.grant_id)
                .with_for_update()
            )
            if model is None or model.revoked_at is not None:
                return False
            model.revoked_at = grant.revoked_at
            model.revoked_by_id = grant.revoked_by_id
            if history is not None:
                session.add(FolderHistoryModel.create(history))
            return True

    def change_file_access_mode(
        self,
        file_id: str,
        decide: DecideAccessMode,
    ) -> FileAccessModeChange | None:
        with self._session_factory.begin() as session:
            model = session.scalar(
                select(FileModel).where(FileModel.id == file_id).with_for_update()
            )
            if model is None or model.folder_id is None:
                return None
            folder_grants = _grants(
                session,
                [
                    AccessGrantModel.folder_id == model.folder_id,
                    AccessGrantModel.revoked_at.is_(None),
                ],
            )
            file_grants = _grants(
                session,
                [AccessGrantModel.file_id == file_id, AccessGrantModel.revoked_at.is_(None)],
            )
            change = decide(model.to_domain(), folder_grants, file_grants)
            if change is None:
                return None
            model.update_from_domain(change.record)
            for grant in change.added:
                session.add(AccessGrantModel.create(grant))
            for grant in change.revoked:
                session.execute(
                    update(AccessGrantModel)
                    .where(AccessGrantModel.id == grant.grant_id)
                    .values(revoked_at=grant.revoked_at, revoked_by_id=grant.revoked_by_id)
                    .execution_options(synchronize_session=False)
                )
            if change.history is not None:
                session.flush()
                session.add(FolderHistoryModel.create(change.history))
            return change

    # --- Emergencia ---

    def list_active_emergencies(
        self,
        opened_by_id: str,
        now: datetime,
    ) -> tuple[EmergencyAccess, ...]:
        with self._session_factory() as session:
            models = session.scalars(
                select(EmergencyAccessModel).where(
                    EmergencyAccessModel.opened_by_id == opened_by_id,
                    EmergencyAccessModel.expires_at > now,
                )
            )
            return tuple(model.to_domain() for model in models)

    def open_emergency(
        self,
        access: EmergencyAccess,
        notifications: Sequence[NotificationEvent] = (),
    ) -> None:
        with self._session_factory.begin() as session:
            _lock_folder(session, access.folder_id)
            existing = session.scalar(
                select(EmergencyAccessModel.id).where(
                    EmergencyAccessModel.folder_id == access.folder_id,
                    EmergencyAccessModel.opened_by_id == access.opened_by_id,
                    EmergencyAccessModel.expires_at > access.opened_at,
                )
            )
            if existing is not None:
                raise EmergencyAccessAlreadyOpenError(existing)
            session.add(EmergencyAccessModel.create(access))
            for event in notifications:
                stage_notification(session, event, access.opened_at)

    def get_emergency(self, emergency_id: str) -> EmergencyAccess | None:
        with self._session_factory() as session:
            model = session.get(EmergencyAccessModel, emergency_id)
            return model.to_domain() if model is not None else None

    # --- Rotina do fim e do vencimento ---

    def pending_grant_expirations(self, now: datetime) -> tuple[AccessGrant, ...]:
        with self._session_factory() as session:
            return _grants(
                session,
                [
                    AccessGrantModel.grant_type == GrantType.USER.value,
                    AccessGrantModel.revoked_at.is_(None),
                    AccessGrantModel.expires_at <= now,
                    AccessGrantModel.expiry_recorded_at.is_(None),
                ],
            )

    def pending_emergency_ends(self, now: datetime) -> tuple[EmergencyAccess, ...]:
        with self._session_factory() as session:
            models = session.scalars(
                select(EmergencyAccessModel)
                .where(
                    EmergencyAccessModel.expires_at <= now,
                    EmergencyAccessModel.end_recorded_at.is_(None),
                )
                .order_by(EmergencyAccessModel.expires_at)
            )
            return tuple(model.to_domain() for model in models)

    def mark_grant_expiry_recorded(self, grant_id: str, now: datetime) -> bool:
        with self._session_factory.begin() as session:
            result = session.execute(
                update(AccessGrantModel)
                .where(
                    AccessGrantModel.id == grant_id,
                    AccessGrantModel.expiry_recorded_at.is_(None),
                )
                .values(expiry_recorded_at=now)
                .execution_options(synchronize_session=False)
            )
            return result.rowcount == 1

    def mark_emergency_end_recorded(self, emergency_id: str, now: datetime) -> bool:
        with self._session_factory.begin() as session:
            result = session.execute(
                update(EmergencyAccessModel)
                .where(
                    EmergencyAccessModel.id == emergency_id,
                    EmergencyAccessModel.end_recorded_at.is_(None),
                )
                .values(end_recorded_at=now)
                .execution_options(synchronize_session=False)
            )
            return result.rowcount == 1

    # --- Historico (ADR-029) ---

    def list_history(self, folder_id: str) -> tuple[FolderHistoryEntry, ...]:
        with self._session_factory() as session:
            models = session.scalars(
                select(FolderHistoryModel)
                .where(FolderHistoryModel.folder_id == folder_id)
                .order_by(FolderHistoryModel.occurred_at, FolderHistoryModel.id)
            )
            return tuple(model.to_domain() for model in models)


def _lock_folder(session: Session, folder_id: str) -> FolderModel | None:
    model = session.scalar(
        select(FolderModel).where(FolderModel.id == folder_id).with_for_update()
    )
    if model is None or model.deleted_at is not None:
        return None
    return model


def _ensure_unique_name(session: Session, folder: Folder) -> None:
    """Confere antes de gravar, para responder 409 sem depender da mensagem do indice."""

    conditions = [
        FolderModel.id != folder.folder_id,
        FolderModel.deleted_at.is_(None),
        func.lower(FolderModel.name) == folder_name_key(folder.name),
    ]
    if folder.parent_id is not None:
        conditions.append(FolderModel.parent_id == folder.parent_id)
    else:
        conditions.extend(
            [
                FolderModel.parent_id.is_(None),
                FolderModel.owner_property_id == folder.owner.property_id,
                func.coalesce(FolderModel.owner_sector_id, "") == (folder.owner.sector_id or ""),
            ]
        )
    if session.scalar(select(exists().where(*conditions))):
        raise FolderNameAlreadyExistsError


def _has_active_same_target(session: Session, grant: AccessGrant, now: datetime) -> bool:
    conditions = [
        AccessGrantModel.revoked_at.is_(None),
        AccessGrantModel.grant_type == grant.grant_type.value,
        _same(AccessGrantModel.folder_id, grant.folder_id),
        _same(AccessGrantModel.file_id, grant.file_id),
        _same(AccessGrantModel.role_code, grant.role_code),
        _same(AccessGrantModel.property_id, grant.property_id),
        _same(AccessGrantModel.sector_id, grant.sector_id),
        _same(AccessGrantModel.user_id, grant.user_id),
    ]
    if grant.is_individual:
        # A individual vencida pode ser concedida de novo (contrato, `createFolderGrant`).
        conditions.append(AccessGrantModel.expires_at > now)
    return bool(session.scalar(select(exists().where(and_(*conditions)))))


def _same(column, value):
    return column.is_(None) if value is None else column == value


def _grants(session: Session, conditions: list) -> tuple[AccessGrant, ...]:
    models = session.scalars(
        select(AccessGrantModel)
        .where(*conditions)
        .order_by(AccessGrantModel.granted_at, AccessGrantModel.id)
    )
    return tuple(model.to_domain() for model in models)


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
