"""Montagem dos servicos de pasta em memoria para os testes unitarios (SPEC-002).

Uma sede com Financeiro e RH e um hotel. Cada pessoa tem um papel fixo:

- `FIN_MANAGER`: responsavel do setor Financeiro da sede;
- `HR_MANAGER`: responsavel do RH da sede (outro setor, US2-c4);
- `HQ_MANAGER`: responsavel da propriedade-sede, sem setor (US2-c5);
- `HOTEL_MANAGER`: responsavel da propriedade do hotel;
- `AUDITOR`: colaborador do RH com o perfil `auditoria`;
- `ADMIN`: perfil `admin`, sem acesso as pastas salvo a emergencia (ADR-054, item 8);
- `DIRECTOR`: com `files.folders.readAll` (Diretoria, US4).

O relogio e manual: `harness.advance(...)` passa o tempo para conferir a validade.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta

from access_fakes import FakeOrganization, FakeUsers, ImmediateExecutor

from files_api.application.access_context_service import AccessContextService
from files_api.application.access_grant_service import AccessGrantService, GrantInput
from files_api.application.emergency_access_service import EmergencyAccessService
from files_api.application.file_query_service import FileQueryService
from files_api.application.file_search_service import FileSearchService
from files_api.application.folder_access import FolderAccess
from files_api.application.folder_grant_options_service import FolderGrantOptionsService
from files_api.application.folder_service import FolderService
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.folder_repository import FolderRepository
from files_api.application.ports.organization_directory import (
    DirectoryProperty,
    DirectorySector,
    ManagedUnits,
    PropertyInfo,
)
from files_api.application.ports.user_access_directory import OfficialLink, RoleEntry
from files_api.domain.access import GrantType
from files_api.domain.file import (
    FileContentType,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)
from files_api.domain.folder import PropertyType
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_FOLDERS_READ_ALL,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.audit import InMemoryAccessAuditLog
from files_api.infrastructure.repositories import InMemoryFolderRepository

HQ, HOTEL = "property-hq", "property-hotel"
FIN, HR = "sector-fin", "sector-hr"

FIN_MANAGER, HR_MANAGER, HQ_MANAGER = "user-fin-manager", "user-hr-manager", "user-hq-manager"
HOTEL_MANAGER, AUDITOR, ADMIN, DIRECTOR = "user-hotel", "user-auditor", "user-admin", "user-dir"

START = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
CID = "cid-teste"


def principal(user_id: str, *codes: str) -> Principal:
    """Principal com `read` e `create`, ou com as permissoes informadas."""

    granted = codes or (FILES_READ, FILES_CREATE)
    return Principal(user_id, tuple(GrantedPermission(code) for code in granted))


DIRECTOR_PRINCIPAL = principal(DIRECTOR, FILES_READ, FILES_FOLDERS_READ_ALL)


def role(code: str) -> GrantInput:
    return GrantInput(GrantType.ROLE, role_code=code)


def unit(property_id: str, sector_id: str | None = None) -> GrantInput:
    if sector_id is None:
        return GrantInput(GrantType.PROPERTY, property_id=property_id)
    return GrantInput(GrantType.PROPERTY_SECTOR, property_id=property_id, sector_id=sector_id)


def individual(user_id: str, reason: str | None, expires_at: datetime | None) -> GrantInput:
    return GrantInput(GrantType.USER, user_id=user_id, reason=reason, expires_at=expires_at)


class NoUploaderNames:
    """Nomes de quem enviou fora do que estes testes conferem (SPEC-001, R6)."""

    def names_by_id(self, user_ids, correlation_id=None) -> dict[str, str]:
        return {}


@dataclass
class FolderHarness:
    now: datetime = START
    users: FakeUsers = field(default_factory=FakeUsers)
    organization: FakeOrganization = field(default_factory=FakeOrganization)
    audit: InMemoryAccessAuditLog = field(default_factory=InMemoryAccessAuditLog)
    folders: FolderRepository = field(default_factory=InMemoryFolderRepository)
    # Com o repositorio SQL de pastas, o de arquivos vem junto (testes de integracao).
    files: FileRepository | None = None

    def __post_init__(self) -> None:
        if self.files is None:
            self.files = self.folders.files
        self.organization.properties = {
            HQ: PropertyInfo(HQ, "Sede", PropertyType.HEADQUARTERS),
            HOTEL: PropertyInfo(HOTEL, "Hotel Centro", PropertyType.HOTEL),
        }
        self.organization.directory = (
            DirectoryProperty(
                HQ,
                "Sede",
                PropertyType.HEADQUARTERS,
                (DirectorySector(FIN, "Financeiro"), DirectorySector(HR, "RH")),
            ),
            DirectoryProperty(HOTEL, "Hotel Centro", PropertyType.HOTEL),
        )
        self.organization.managed = {
            FIN_MANAGER: ManagedUnits(property_sectors=frozenset({(HQ, FIN)})),
            HR_MANAGER: ManagedUnits(property_sectors=frozenset({(HQ, HR)})),
            HQ_MANAGER: ManagedUnits(properties=frozenset({HQ})),
            HOTEL_MANAGER: ManagedUnits(properties=frozenset({HOTEL})),
        }
        self.users.links = {
            FIN_MANAGER: OfficialLink(HQ, FIN),
            HR_MANAGER: OfficialLink(HQ, HR),
            HQ_MANAGER: OfficialLink(HQ, None),
            HOTEL_MANAGER: OfficialLink(HOTEL, None),
            AUDITOR: OfficialLink(HQ, HR),
        }
        self.users.roles = {AUDITOR: frozenset({"auditoria"}), ADMIN: frozenset({"admin"})}
        self.users.names = {AUDITOR: "Carla", ADMIN: "Paulo", FIN_MANAGER: "Ana", HR_MANAGER: "Rui"}
        self.users.role_directory = (
            RoleEntry("auditoria", "Auditoria"),
            RoleEntry("contabil", "Contabil"),
        )
        contexts = AccessContextService(self.users, self.organization, ImmediateExecutor())
        self.access = FolderAccess(self.folders, contexts, self.audit, clock=lambda: self.now)
        self.folder_service = FolderService(self.access, self.organization)
        self.grants = AccessGrantService(
            self.access, self.files, self.users, self.organization
        )
        self.options = FolderGrantOptionsService(self.access, self.users, self.organization)
        self.emergency = EmergencyAccessService(
            self.access, self.users, self.organization, time_zone="America/Sao_Paulo"
        )
        self.query = FileQueryService(self.files, NoUploaderNames(), self.access)
        self.search = FileSearchService(self.files, NoUploaderNames(), self.access)

    def advance(self, delta: timedelta) -> None:
        self.now += delta

    def create_folder(self, name: str = "Contratos", by: str = FIN_MANAGER, parent_id=None):
        return self.folder_service.create(principal(by), name, parent_id, CID)

    def put_file(
        self,
        folder_id: str | None,
        file_id: str = "file-1",
        status: FileStatus = FileStatus.RELEASED,
        purpose: FilePurpose = FilePurpose.GENERAL,
    ) -> FileRecord:
        record = FileRecord.create(
            file_id=file_id,
            data=NewFile(
                content_type=FileContentType.PDF, size_bytes=1000, purpose=purpose, name=file_id
            ),
            uploaded_by_id=FIN_MANAGER,
            now=self.now,
        )
        record = replace(record, status=status, folder_id=folder_id)
        self.files.save(record)
        return record

    def audit_actions(self) -> list[str]:
        return [event.action.value for event in self.audit.events]

    def history_actions(self, folder_id: str) -> list[str]:
        return [entry.action.value for entry in self.folders.list_history(folder_id)]
