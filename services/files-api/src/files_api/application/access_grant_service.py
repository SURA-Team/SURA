"""Quem acessa a pasta e o arquivo: consultar, conceder, retirar e o modo do arquivo.

SPEC-002, Historias 2 e 3 e FR-014; ADR-054, item 3; `DEC-080` q3 e decisoes M2 a M4
do plano.

- So os responsaveis da unidade dona concedem, retiram e trocam o modo do arquivo.
- Por perfil e por unidade: historico na mesma transacao e "Alteracoes de cadastro".
  Individual: so "Acesso excepcional a arquivos", com o motivo e a validade.
- Ao passar a `own`, o arquivo recebe a copia das concessoes vigentes da pasta; ao
  voltar a `folder`, as proprias sao retiradas (M2 e M4).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from files_api.application.errors import (
    InvalidFileInputError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.folder_access import FolderAccess, new_id, raise_if_denied
from files_api.application.folder_service import actor_id
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.folder_repository import FileAccessModeChange
from files_api.application.ports.organization_directory import OrganizationDirectory
from files_api.application.ports.user_access_directory import (
    DirectoryUnavailableError,
    UserAccessDirectory,
)
from files_api.application.unit_names import (
    OwnerUnitView,
    UnitNames,
    resolve_unit_names,
)
from files_api.domain.access import (
    ADMIN_ROLE,
    AccessGrant,
    GrantType,
    InvalidReasonError,
    normalize_reason,
)
from files_api.domain.access_audit import AccessAuditAction
from files_api.domain.file import FileAccessMode, FileRecord, FileStatus
from files_api.domain.folder import Folder, FolderHistoryAction, FolderHistoryEntry
from files_api.domain.permissions import FILES_READ, Principal

# Campos de cada tipo (`CreateAccessGrantInput`; tabela de `createFolderGrant`).
_FIELDS_BY_TYPE = {
    GrantType.ROLE: ("roleCode",),
    GrantType.PROPERTY: ("propertyId",),
    GrantType.PROPERTY_SECTOR: ("propertyId", "sectorId"),
    GrantType.USER: ("userId", "reason", "expiresAt"),
}
_ALL_FIELDS = ("roleCode", "propertyId", "sectorId", "userId", "reason", "expiresAt")


@dataclass(frozen=True, slots=True)
class GrantInput:
    grant_type: GrantType
    role_code: str | None = None
    property_id: str | None = None
    sector_id: str | None = None
    user_id: str | None = None
    reason: str | None = None
    expires_at: datetime | None = None

    def value_of(self, field: str) -> Any:
        return {
            "roleCode": self.role_code,
            "propertyId": self.property_id,
            "sectorId": self.sector_id,
            "userId": self.user_id,
            "reason": self.reason,
            "expiresAt": self.expires_at,
        }[field]


@dataclass(frozen=True, slots=True)
class GrantView:
    grant: AccessGrant
    expired: bool
    role_name: str | None = None
    property_name: str | None = None
    sector_name: str | None = None
    user_name: str | None = None


@dataclass(frozen=True, slots=True)
class FolderAccessView:
    folder: Folder
    owner: OwnerUnitView
    can_manage_access: bool
    grants: tuple[GrantView, ...]


@dataclass(frozen=True, slots=True)
class FileAccessView:
    record: FileRecord
    folder_id: str
    can_manage_access: bool
    grants: tuple[GrantView, ...]


class AccessGrantService:
    def __init__(
        self,
        access: FolderAccess,
        files: FileRepository,
        users: UserAccessDirectory,
        organization: OrganizationDirectory,
    ) -> None:
        self._access = access
        self._folders = access.folders
        self._files = files
        self._users = users
        self._organization = organization

    # --- Pasta ---

    def get_folder_access(
        self, principal: Principal, folder_id: str, correlation_id: str | None
    ) -> FolderAccessView:
        _require_read(principal)
        folder = self._access.folder_or_404(folder_id)
        now = self._access.clock()
        context = self._access.context(principal, correlation_id)
        self._access.require_folder_access(context, folder, self._access.evaluator(context, now))
        grants = self._folders.list_grants(folder_id=folder_id)
        views, names = self._views(grants, now, correlation_id, extra_owner=folder)
        return FolderAccessView(
            folder=folder,
            owner=names.view(folder.owner),
            can_manage_access=context.manages(folder.owner),
            grants=views,
        )

    def create_folder_grant(
        self,
        principal: Principal,
        folder_id: str,
        data: GrantInput,
        correlation_id: str | None,
    ) -> GrantView:
        folder = self._managed_folder(principal, folder_id, correlation_id)
        grant = self._new_grant(principal, data, correlation_id, folder_id=folder.folder_id)
        return self._save_grant(principal, folder, grant, correlation_id)

    def delete_folder_grant(
        self,
        principal: Principal,
        folder_id: str,
        grant_id: str,
        correlation_id: str | None,
    ) -> None:
        folder = self._managed_folder(principal, folder_id, correlation_id)
        grant = self._folders.get_grant(grant_id)
        if grant is None or grant.folder_id != folder.folder_id or grant.revoked_at is not None:
            return
        self._revoke(principal, folder, grant, correlation_id)

    # --- Arquivo da pasta (M3) ---

    def get_file_access(
        self,
        principal: Principal,
        folder_id: str,
        file_id: str,
        correlation_id: str | None,
    ) -> FileAccessView:
        _require_read(principal)
        folder = self._access.folder_or_404(folder_id)
        record = self._file_in(folder, file_id)
        now = self._access.clock()
        context = self._access.context(principal, correlation_id)
        evaluator = self._access.evaluator(context, now)
        decision = self._access.file_decision(context, folder, record, evaluator)
        raise_if_denied(decision)
        return self._file_view(record, folder, context.manages(folder.owner), now, correlation_id)

    def set_file_access_mode(
        self,
        principal: Principal,
        folder_id: str,
        file_id: str,
        mode: FileAccessMode,
        correlation_id: str | None,
    ) -> FileAccessView:
        folder = self._managed_folder(principal, folder_id, correlation_id)
        record = self._file_in(folder, file_id)
        actor = actor_id(principal)
        now = self._access.clock()

        def decide(
            current: FileRecord,
            folder_grants: tuple[AccessGrant, ...],
            file_grants: tuple[AccessGrant, ...],
        ) -> FileAccessModeChange | None:
            if current.access_mode is mode:
                return None
            if mode is FileAccessMode.OWN:
                added = tuple(
                    grant.copied_to_file(new_id("grant"), current.file_id, actor, now)
                    for grant in folder_grants
                    if grant.is_active(now)
                )
                details = _mode_details(current.access_mode, mode, copied=added)
                return FileAccessModeChange(
                    record=current.with_access_mode(mode, now),
                    added=added,
                    history=_history(
                        folder, FolderHistoryAction.FILE_ACCESS_MODE_CHANGED, actor, now, details,
                        file_id=current.file_id,
                    ),
                )
            revoked = tuple(grant.revoked(actor, now) for grant in file_grants)
            details = _mode_details(current.access_mode, mode, removed=revoked)
            return FileAccessModeChange(
                record=current.with_access_mode(mode, now),
                revoked=revoked,
                history=_history(
                    folder, FolderHistoryAction.FILE_ACCESS_MODE_CHANGED, actor, now, details,
                    file_id=current.file_id,
                ),
            )

        change = self._folders.change_file_access_mode(record.file_id, decide)
        if change is not None:
            assert change.history is not None
            self._access.record(
                AccessAuditAction.FILE_ACCESS_MODE_CHANGED,
                actor,
                "file",
                record.file_id,
                now,
                correlation_id,
                folder_id=folder.folder_id,
                file_id=record.file_id,
                details=change.history.details,
            )
            for grant in change.added:
                if grant.is_individual:
                    self._audit_individual_created(actor, grant, now, correlation_id, folder)
            for grant in change.revoked:
                if grant.is_individual:
                    self._audit_individual_revoked(
                        actor, grant, now, correlation_id, folder, cause="fileAccessModeChanged"
                    )
            record = change.record

        return self._file_view(record, folder, True, now, correlation_id)

    def create_file_grant(
        self,
        principal: Principal,
        folder_id: str,
        file_id: str,
        data: GrantInput,
        correlation_id: str | None,
    ) -> GrantView:
        folder = self._managed_folder(principal, folder_id, correlation_id)
        record = self._file_in(folder, file_id)
        if record.access_mode is not FileAccessMode.OWN:
            raise InvalidFileInputError("mode")
        grant = self._new_grant(principal, data, correlation_id, file_id=record.file_id)
        return self._save_grant(principal, folder, grant, correlation_id)

    def delete_file_grant(
        self,
        principal: Principal,
        folder_id: str,
        file_id: str,
        grant_id: str,
        correlation_id: str | None,
    ) -> None:
        folder = self._managed_folder(principal, folder_id, correlation_id)
        record = self._file_in(folder, file_id)
        grant = self._folders.get_grant(grant_id)
        if grant is None or grant.file_id != record.file_id or grant.revoked_at is not None:
            return
        self._revoke(principal, folder, grant, correlation_id)

    # --- Apoio ---

    def _managed_folder(
        self, principal: Principal, folder_id: str, correlation_id: str | None
    ) -> Folder:
        actor_id(principal)
        folder = self._access.folder_or_404(folder_id)
        context = self._access.context(principal, correlation_id, for_management=True)
        self._access.require_manager(context, folder.owner)
        return folder

    def _file_in(self, folder: Folder, file_id: str) -> FileRecord:
        record = self._files.get_by_id(file_id)
        if (
            record is None
            or record.folder_id != folder.folder_id
            or record.status is FileStatus.REMOVED
        ):
            raise StoredFileNotFoundError
        return record

    def _new_grant(
        self,
        principal: Principal,
        data: GrantInput,
        correlation_id: str | None,
        *,
        folder_id: str | None = None,
        file_id: str | None = None,
    ) -> AccessGrant:
        allowed = _FIELDS_BY_TYPE[data.grant_type]
        for field in _ALL_FIELDS:
            present = data.value_of(field) is not None
            if field in allowed and not present:
                raise InvalidFileInputError(field)
            if field not in allowed and present:
                raise InvalidFileInputError(field)

        now = self._access.clock()
        reason = None
        if data.grant_type is GrantType.ROLE and data.role_code == ADMIN_ROLE:
            # O `admin` nao acessa o conteudo das pastas pelo perfil (ADR-054, item 5).
            raise InvalidFileInputError("roleCode")
        if data.grant_type in (GrantType.PROPERTY, GrantType.PROPERTY_SECTOR):
            assert data.property_id is not None
            found = self._organization.lookup_properties([data.property_id], correlation_id)
            if data.property_id not in found:
                raise InvalidFileInputError("propertyId")
        if data.grant_type is GrantType.USER:
            assert data.user_id is not None and data.reason is not None
            assert data.expires_at is not None
            try:
                reason = normalize_reason(data.reason)
            except InvalidReasonError as error:
                raise InvalidFileInputError("reason") from error
            if data.expires_at <= now:
                raise InvalidFileInputError("expiresAt")
            if data.user_id not in self._users.lookup_users([data.user_id], correlation_id):
                raise InvalidFileInputError("userId")

        return AccessGrant(
            grant_id=new_id("grant"),
            grant_type=data.grant_type,
            granted_by_id=actor_id(principal),
            granted_at=now,
            folder_id=folder_id,
            file_id=file_id,
            role_code=data.role_code,
            property_id=data.property_id,
            sector_id=data.sector_id,
            user_id=data.user_id,
            reason=reason,
            expires_at=data.expires_at,
        )

    def _save_grant(
        self,
        principal: Principal,
        folder: Folder,
        grant: AccessGrant,
        correlation_id: str | None,
    ) -> GrantView:
        actor = actor_id(principal)
        now = grant.granted_at
        if grant.is_individual:
            self._folders.add_grant(grant, None, now)
            self._audit_individual_created(actor, grant, now, correlation_id, folder)
        else:
            details = _grant_details(grant)
            self._folders.add_grant(
                grant,
                _history(
                    folder, FolderHistoryAction.GRANT_CREATED, actor, now, details,
                    file_id=grant.file_id,
                ),
                now,
            )
            self._access.record(
                AccessAuditAction.GRANT_CREATED,
                actor,
                "accessGrant",
                grant.grant_id,
                now,
                correlation_id,
                folder_id=folder.folder_id,
                file_id=grant.file_id,
                details=details,
            )
        views, _ = self._views((grant,), now, correlation_id)
        return views[0]

    def _revoke(
        self,
        principal: Principal,
        folder: Folder,
        grant: AccessGrant,
        correlation_id: str | None,
    ) -> None:
        actor = actor_id(principal)
        now = self._access.clock()
        revoked = grant.revoked(actor, now)
        if grant.is_individual:
            if self._folders.revoke_grant(revoked, None):
                self._audit_individual_revoked(
                    actor, grant, now, correlation_id, folder, cause="revoked"
                )
            return
        details = _grant_details(grant)
        history = _history(
            folder, FolderHistoryAction.GRANT_REVOKED, actor, now, details, file_id=grant.file_id
        )
        if self._folders.revoke_grant(revoked, history):
            self._access.record(
                AccessAuditAction.GRANT_REVOKED,
                actor,
                "accessGrant",
                grant.grant_id,
                now,
                correlation_id,
                folder_id=folder.folder_id,
                file_id=grant.file_id,
                details=details,
            )

    def _audit_individual_created(
        self,
        actor: str,
        grant: AccessGrant,
        now: datetime,
        correlation_id: str | None,
        folder: Folder,
    ) -> None:
        self._access.record(
            AccessAuditAction.INDIVIDUAL_GRANT_CREATED,
            actor,
            "accessGrant",
            grant.grant_id,
            now,
            correlation_id,
            folder_id=folder.folder_id,
            file_id=grant.file_id,
            details={
                "grantedUserId": grant.user_id,
                "reason": grant.reason,
                "expiresAt": grant.expires_at.isoformat() if grant.expires_at else None,
            },
        )

    def _audit_individual_revoked(
        self,
        actor: str,
        grant: AccessGrant,
        now: datetime,
        correlation_id: str | None,
        folder: Folder,
        cause: str,
    ) -> None:
        self._access.record(
            AccessAuditAction.INDIVIDUAL_GRANT_REVOKED,
            actor,
            "accessGrant",
            grant.grant_id,
            now,
            correlation_id,
            folder_id=folder.folder_id,
            file_id=grant.file_id,
            details={"grantedUserId": grant.user_id, "cause": cause},
        )

    def _file_view(
        self,
        record: FileRecord,
        folder: Folder,
        can_manage: bool,
        now: datetime,
        correlation_id: str | None,
    ) -> FileAccessView:
        grants: tuple[GrantView, ...] = ()
        if record.access_mode is FileAccessMode.OWN:
            grants, _ = self._views(
                self._folders.list_grants(file_id=record.file_id), now, correlation_id
            )
        return FileAccessView(
            record=record,
            folder_id=folder.folder_id,
            can_manage_access=can_manage,
            grants=grants,
        )

    def _views(
        self,
        grants: tuple[AccessGrant, ...],
        now: datetime,
        correlation_id: str | None,
        extra_owner: Folder | None = None,
    ) -> tuple[tuple[GrantView, ...], UnitNames]:
        """Nomes vindos dos servicos donos, a cada resposta; ausentes se nao vierem."""

        role_names: dict[str, str] = {}
        if any(grant.grant_type is GrantType.ROLE for grant in grants):
            try:
                role_names = {role.code: role.name for role in self._users.list_roles(correlation_id)}
            except DirectoryUnavailableError:
                pass
        user_names: dict[str, str] = {}
        user_ids = [grant.user_id for grant in grants if grant.user_id]
        if user_ids:
            try:
                user_names = self._users.lookup_users(user_ids, correlation_id)
            except DirectoryUnavailableError:
                pass
        property_ids = [grant.property_id for grant in grants if grant.property_id]
        pairs = [
            (grant.property_id, grant.sector_id)
            for grant in grants
            if grant.property_id and grant.sector_id
        ]
        if extra_owner is not None:
            property_ids.append(extra_owner.owner.property_id)
            if extra_owner.owner.sector_id is not None:
                pairs.append((extra_owner.owner.property_id, extra_owner.owner.sector_id))
        names = resolve_unit_names(self._organization, property_ids, pairs, correlation_id)

        views = tuple(
            GrantView(
                grant=grant,
                expired=grant.is_expired(now),
                role_name=role_names.get(grant.role_code) if grant.role_code else None,
                property_name=names.property_name(grant.property_id),
                sector_name=names.sector_name(grant.property_id, grant.sector_id),
                user_name=user_names.get(grant.user_id) if grant.user_id else None,
            )
            for grant in grants
        )
        return views, names


def _require_read(principal: Principal) -> None:
    if not principal.has_unrestricted(FILES_READ):
        raise PermissionDeniedError(FILES_READ)


def _grant_details(grant: AccessGrant) -> dict[str, Any]:
    details: dict[str, Any] = {"grantId": grant.grant_id, "type": grant.grant_type.value}
    for key, value in (
        ("roleCode", grant.role_code),
        ("propertyId", grant.property_id),
        ("sectorId", grant.sector_id),
        ("fileId", grant.file_id),
    ):
        if value is not None:
            details[key] = value
    return details


def _mode_details(
    previous: FileAccessMode,
    mode: FileAccessMode,
    copied: tuple[AccessGrant, ...] = (),
    removed: tuple[AccessGrant, ...] = (),
) -> dict[str, Any]:
    """M4: o modo anterior e o novo e as concessoes por perfil e por unidade."""

    details: dict[str, Any] = {"previousMode": previous.value, "mode": mode.value}
    if copied:
        details["copiedGrants"] = [_grant_details(g) for g in copied if not g.is_individual]
    if removed:
        details["removedGrants"] = [_grant_details(g) for g in removed if not g.is_individual]
    return details


def _history(
    folder: Folder,
    action: FolderHistoryAction,
    actor: str,
    now: datetime,
    details: dict[str, Any],
    file_id: str | None = None,
) -> FolderHistoryEntry:
    return FolderHistoryEntry(
        entry_id=new_id("history"),
        folder_id=folder.folder_id,
        action=action,
        actor_id=actor,
        occurred_at=now,
        details=details,
        file_id=file_id,
    )
