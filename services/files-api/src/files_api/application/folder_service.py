"""Pastas: listar, criar, consultar, renomear e excluir (SPEC-002, Historia 1 e FR-017).

- Criar: so os responsaveis da unidade dona (FR-001, `DEC-080` q2); na raiz, a unidade
  dona vem do vinculo oficial de quem cria; na subpasta, e a da pasta-mae (FR-002).
- Nome: sem repeticao no mesmo nivel, sem diferenciar maiusculas (FR-023).
- Renomear e excluir: `files.files.create` e o acesso a pasta (ADR-054, item 4).
- Cada alteracao grava o historico na mesma transacao e o evento de "Alteracoes de
  cadastro" (ADR-029; ADR-054, item 10).
"""

from __future__ import annotations

from dataclasses import dataclass

from files_api.application.errors import (
    AccessSourceUnavailableError,
    FolderAccessDeniedError,
    FolderNotEmptyError,
    FolderNotFoundError,
    InvalidFileInputError,
    PermissionDeniedError,
)
from files_api.application.folder_access import FolderAccess, new_id
from files_api.application.pagination import PagedResult, Slice, paginate
from files_api.application.ports.folder_repository import (
    FolderListItem,
    FolderListQuery,
)
from files_api.application.ports.organization_directory import OrganizationDirectory
from files_api.application.ports.permission_resolver import AccessTokenRejectedError
from files_api.application.ports.user_access_directory import DirectoryUnavailableError
from files_api.application.unit_names import OwnerUnitView, UnitNames, names_for_owners
from files_api.domain.access import AccessContext, AccessEvaluator, DenialReason
from files_api.domain.access_audit import AccessAuditAction
from files_api.domain.emergency_access import EmergencyAccess
from files_api.domain.folder import (
    Folder,
    FolderHistoryAction,
    FolderHistoryEntry,
    InvalidFolderNameError,
    OwnerUnit,
    normalize_folder_name,
)
from files_api.domain.permissions import FILES_CREATE, FILES_READ, Principal


@dataclass(frozen=True, slots=True)
class FolderView:
    folder: Folder
    owner: OwnerUnitView
    can_manage_access: bool
    emergency: EmergencyAccess | None = None
    shared_without_parent: bool = False
    content_locked: bool = False


@dataclass(frozen=True, slots=True)
class FolderList:
    page: PagedResult[FolderView]
    can_create_folder: bool


class FolderService:
    def __init__(self, access: FolderAccess, organization: OrganizationDirectory) -> None:
        self._access = access
        self._folders = access.folders
        self._organization = organization

    # --- Listar ---

    def list(
        self,
        principal: Principal,
        parent_id: str | None,
        search: str | None,
        page: int,
        page_size: int,
        correlation_id: str | None,
    ) -> FolderList:
        _require(principal, FILES_READ)
        now = self._access.clock()
        can_create = principal.has_unrestricted(FILES_CREATE)
        context = self._access.context(principal, correlation_id, for_management=can_create)
        evaluator = self._access.evaluator(context, now)

        parent = None
        if parent_id is not None:
            parent = self._access.folder_or_404(parent_id)
            self._access.require_folder_access(context, parent, evaluator)

        scope = self._access.scope(context, now)

        def fetch(offset: int, limit: int) -> Slice[FolderListItem]:
            result = self._folders.list_folders(
                FolderListQuery(
                    scope=scope,
                    parent_id=parent_id,
                    search_text=search,
                    offset=offset,
                    limit=limit,
                    # O `admin` ve o nome das pastas da raiz para abrir o acesso de
                    # emergencia, sem o conteudo (FR-024; ADR-054, item 5).
                    include_locked_roots=parent_id is None and context.is_admin,
                )
            )
            return Slice(items=result.items, total_items=result.total_items)

        listed = paginate(fetch, page, page_size)
        names = names_for_owners(
            self._organization, (item.folder.owner for item in listed.items), correlation_id
        )
        views = tuple(
            self._view(
                context,
                evaluator,
                item.folder,
                names,
                item.shared_without_parent,
                item.content_locked,
            )
            for item in listed.items
        )
        page_result = PagedResult(
            items=views,
            page=listed.page,
            page_size=listed.page_size,
            total_items=listed.total_items,
            total_pages=listed.total_pages,
        )
        return FolderList(
            page=page_result,
            can_create_folder=can_create
            and self._can_create_here(context, parent, correlation_id),
        )

    # --- Criar ---

    def create(
        self,
        principal: Principal,
        raw_name: str,
        parent_id: str | None,
        correlation_id: str | None,
    ) -> FolderView:
        _require(principal, FILES_CREATE)
        name = _folder_name(raw_name)
        parent = None
        if parent_id is not None:
            parent = self._folders.get_folder(parent_id)
            if parent is None:
                raise InvalidFileInputError("parentId")

        context = self._access.context(principal, correlation_id, for_management=True)
        owner = parent.owner if parent is not None else self._root_owner(context, correlation_id)
        self._access.require_manager(context, owner)

        now = self._access.clock()
        actor = actor_id(principal)
        folder = Folder.create(
            folder_id=new_id("folder"),
            name=name,
            owner=owner,
            created_by_id=actor,
            now=now,
            parent=parent,
        )
        details = {
            "name": folder.name,
            "parentId": folder.parent_id,
            "ownerUnit": _owner_details(folder.owner),
        }
        self._folders.create_folder(
            folder, _history(folder, FolderHistoryAction.FOLDER_CREATED, principal, now, details)
        )
        self._access.record(
            AccessAuditAction.FOLDER_CREATED,
            actor,
            "folder",
            folder.folder_id,
            now,
            correlation_id,
            folder_id=folder.folder_id,
            details=details,
        )
        names = names_for_owners(self._organization, [folder.owner], correlation_id)
        return FolderView(folder=folder, owner=names.view(folder.owner), can_manage_access=True)

    # --- Consultar ---

    def get(self, principal: Principal, folder_id: str, correlation_id: str | None) -> FolderView:
        _require(principal, FILES_READ)
        folder = self._access.folder_or_404(folder_id)
        now = self._access.clock()
        context = self._access.context(principal, correlation_id)
        evaluator = self._access.evaluator(context, now)
        decision = self._access.require_folder_access(context, folder, evaluator)
        names = names_for_owners(self._organization, [folder.owner], correlation_id)
        return FolderView(
            folder=folder,
            owner=names.view(folder.owner),
            can_manage_access=context.manages(folder.owner),
            emergency=decision.emergency,
        )

    # --- Renomear ---

    def rename(
        self,
        principal: Principal,
        folder_id: str,
        raw_name: str,
        correlation_id: str | None,
    ) -> FolderView:
        _require(principal, FILES_CREATE)
        name = _folder_name(raw_name)
        folder = self._access.folder_or_404(folder_id)
        now = self._access.clock()
        context = self._access.context(principal, correlation_id)
        evaluator = self._access.evaluator(context, now)
        decision = self._access.require_folder_access(context, folder, evaluator)

        if name != folder.name:
            actor = actor_id(principal)
            renamed = folder.renamed(name, now)
            details = {"previousName": folder.name, "name": name}
            self._folders.rename_folder(
                renamed,
                _history(renamed, FolderHistoryAction.FOLDER_RENAMED, principal, now, details),
            )
            self._access.record(
                AccessAuditAction.FOLDER_RENAMED,
                actor,
                "folder",
                folder.folder_id,
                now,
                correlation_id,
                folder_id=folder.folder_id,
                details=details,
            )
            folder = renamed

        names = names_for_owners(self._organization, [folder.owner], correlation_id)
        return FolderView(
            folder=folder,
            owner=names.view(folder.owner),
            can_manage_access=context.manages(folder.owner),
            emergency=decision.emergency,
        )

    # --- Excluir ---

    def delete(self, principal: Principal, folder_id: str, correlation_id: str | None) -> None:
        _require(principal, FILES_CREATE)
        folder = self._access.folder_or_404(folder_id)
        now = self._access.clock()
        context = self._access.context(principal, correlation_id)
        self._access.require_folder_access(context, folder, self._access.evaluator(context, now))

        actor = actor_id(principal)
        details = {"name": folder.name, "ownerUnit": _owner_details(folder.owner)}
        result = self._folders.delete_folder(
            folder_id,
            actor,
            now,
            _history(folder, FolderHistoryAction.FOLDER_DELETED, principal, now, details),
        )
        if not result.deleted:
            if result.has_files or result.has_subfolders:
                raise FolderNotEmptyError(result.has_files, result.has_subfolders)
            raise FolderNotFoundError

        self._access.record(
            AccessAuditAction.FOLDER_DELETED,
            actor,
            "folder",
            folder_id,
            now,
            correlation_id,
            folder_id=folder_id,
            details=details,
        )
        for grant in result.revoked_grants:
            if grant.is_individual:
                self._access.record(
                    AccessAuditAction.INDIVIDUAL_GRANT_REVOKED,
                    actor,
                    "accessGrant",
                    grant.grant_id,
                    now,
                    correlation_id,
                    folder_id=folder_id,
                    details={"grantedUserId": grant.user_id, "cause": "folderDeleted"},
                )

    # --- Apoio ---

    def _view(
        self,
        context: AccessContext,
        evaluator: AccessEvaluator,
        folder: Folder,
        names: UnitNames,
        shared_without_parent: bool,
        content_locked: bool = False,
    ) -> FolderView:
        emergency = None
        if evaluator.emergency_accesses:
            emergency = self._access.folder_decision(context, folder, evaluator).emergency
        return FolderView(
            folder=folder,
            owner=names.view(folder.owner),
            can_manage_access=context.manages(folder.owner),
            emergency=emergency,
            shared_without_parent=shared_without_parent,
            content_locked=content_locked,
        )

    def _can_create_here(
        self,
        context: AccessContext,
        parent: Folder | None,
        correlation_id: str | None,
    ) -> bool:
        """`canCreateFolder` (`DEC-080` q2). Com uma fonte fora, falso."""

        if not context.managers_known:
            return False
        if parent is not None:
            return context.manages(parent.owner)
        try:
            owner = self._root_owner(context, correlation_id)
        except (FolderAccessDeniedError, AccessSourceUnavailableError, DirectoryUnavailableError):
            return False
        return context.manages(owner)

    def _root_owner(self, context: AccessContext, correlation_id: str | None) -> OwnerUnit:
        """Unidade dona da pasta da raiz, pelo vinculo oficial de quem cria (FR-002)."""

        if not context.link_known:
            raise AccessSourceUnavailableError
        property_id = context.official_property_id
        if property_id is None:
            raise FolderAccessDeniedError(DenialReason.OWNER_UNIT.value)
        info = self._organization.lookup_properties([property_id], correlation_id).get(property_id)
        if info is None:
            raise FolderAccessDeniedError(DenialReason.OWNER_UNIT.value)
        owner = OwnerUnit.for_root(property_id, info.property_type, context.official_sector_id)
        if owner is None:
            raise FolderAccessDeniedError(DenialReason.OWNER_UNIT.value)
        return owner


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)


def actor_id(principal: Principal) -> str:
    """Quem faz a alteracao; sem a claim `sub` no token, nao ha a quem atribuir."""

    if principal.user_id is None:
        raise AccessTokenRejectedError
    return principal.user_id


def _folder_name(raw: str) -> str:
    try:
        return normalize_folder_name(raw)
    except InvalidFolderNameError as error:
        raise InvalidFileInputError("name") from error


def _owner_details(owner: OwnerUnit) -> dict[str, str | None]:
    return {"propertyId": owner.property_id, "sectorId": owner.sector_id}


def _history(
    folder: Folder,
    action: FolderHistoryAction,
    principal: Principal,
    now,
    details: dict,
) -> FolderHistoryEntry:
    return FolderHistoryEntry(
        entry_id=new_id("history"),
        folder_id=folder.folder_id,
        action=action,
        actor_id=actor_id(principal),
        occurred_at=now,
        details=details,
    )
