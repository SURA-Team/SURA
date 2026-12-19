"""Busca de arquivos (`searchFiles`), da FEAT-ARQ-007 e da TASK-ARQ-004."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from files_api.application.errors import FolderAccessDeniedError, PermissionDeniedError
from files_api.application.pagination import PagedResult, Slice, paginate
from files_api.application.ports.file_repository import (
    FileRepository,
    FileSearch,
    FileSortBy,
    FolderFilter,
)
from files_api.application.ports.user_directory import UserDirectory
from files_api.application.ports.visibility import VisibilityScope
from files_api.application.uploader_names import FileView, with_uploader_names
from files_api.domain.access import AccessContext, AccessEvaluator, DenialReason
from files_api.domain.file import FileContentType, FilePurpose, FileRecord, FileStatus
from files_api.domain.permissions import FILES_READ, Principal

if TYPE_CHECKING:
    from files_api.application.folder_access import FolderAccess

# Regras de quem aparece na busca, decididas por Eduardo Kipper:
# - so arquivos liberados: em verificacao e removidos nunca aparecem (2026-10-21);
# - fotos de perfil nunca aparecem, nem para quem as enviou (2026-10-06).
# Na SPEC-001, a busca e a biblioteca: so `general` aparece, e a foto da propriedade e o
# anexo do Chat ficam de fora como a foto de perfil (modelo de dados, "Quem ve cada
# arquivo"; ADR-054, item 6).
SEARCHABLE_STATUS = FileStatus.RELEASED
SEARCHABLE_PURPOSE = FilePurpose.GENERAL
EXCLUDED_PURPOSES = frozenset(set(FilePurpose) - {SEARCHABLE_PURPOSE})


@dataclass(frozen=True, slots=True)
class FileSearchCriteria:
    """Texto, filtros, ordenacao e pagina pedidos pelo usuario."""

    page: int = 1
    page_size: int = 20
    search: str | None = None
    content_type: FileContentType | None = None
    uploaded_by_id: str | None = None
    uploaded_from: datetime | None = None
    uploaded_to: datetime | None = None
    sort_by: FileSortBy = FileSortBy.UPLOADED_AT
    descending: bool = True
    # SPEC-002 (`DEC-066` q2): uma pasta, ou so os "Arquivos fora de pastas". Os dois
    # juntos sao recusados pelo schema da rota.
    folder_id: str | None = None
    without_folder: bool = False


class FileSearchService:
    """Busca paginada nos metadados do Servico de Arquivos (ADR-001).

    Quem pode visualizar segue a regra do `FileQueryService` (decisao de Eduardo
    Kipper em 2026-10-21): `files.files.read` sem escopo visualiza qualquer arquivo,
    exceto a foto de perfil de outra pessoa. Como a busca nunca devolve fotos de perfil,
    todo arquivo devolvido e visivel para quem pode buscar.

    O nome de quem enviou vem do Servico de Usuarios, numa consulta por pagina (R6).
    """

    def __init__(
        self,
        repository: FileRepository,
        users: UserDirectory,
        folder_access: FolderAccess | None = None,
    ) -> None:
        self._repository = repository
        self._users = users
        self._folder_access = folder_access

    def search(
        self,
        principal: Principal,
        criteria: FileSearchCriteria,
        correlation_id: str | None = None,
    ) -> PagedResult[FileView]:
        """SPEC-002 (ADR-054, item 9): o arquivo de pasta so aparece para quem o acessa.

        Com uma fonte fora, so somem os arquivos que dependiam dela. `withoutFolder`
        nao consulta Usuarios nem Estrutura para o acesso. Durante uma emergencia, cada
        arquivo devolvido por ela vai para a auditoria.
        """

        if not principal.has_unrestricted(FILES_READ):
            raise PermissionDeniedError(FILES_READ)

        folder_filter = FolderFilter.ANY
        if criteria.without_folder:
            folder_filter = FolderFilter.WITHOUT_FOLDER
        elif criteria.folder_id is not None:
            folder_filter = FolderFilter.IN_FOLDER

        access = self._folder_access
        scope: VisibilityScope | None = None
        context: AccessContext | None = None
        evaluator: AccessEvaluator | None = None
        if folder_filter is not FolderFilter.WITHOUT_FOLDER and access is not None:
            now = access.clock()
            context = access.context(principal, correlation_id)
            evaluator = access.evaluator(context, now)
            scope = access.scope(context, now)
            if criteria.folder_id is not None:
                folder = access.folder_or_404(criteria.folder_id)
                # A pasta pedida precisa ser acessivel; o arquivo dela segue o proprio modo.
                access.require_folder_access(context, folder, evaluator)
        elif folder_filter is FolderFilter.IN_FOLDER:
            raise FolderAccessDeniedError(DenialReason.FOLDER_ACCESS.value)

        def fetch(offset: int, limit: int) -> Slice[FileRecord]:
            page = self._repository.search(
                FileSearch(
                    status=SEARCHABLE_STATUS,
                    excluded_purposes=EXCLUDED_PURPOSES,
                    search_text=criteria.search,
                    content_type=criteria.content_type,
                    uploaded_by_id=criteria.uploaded_by_id,
                    uploaded_from=criteria.uploaded_from,
                    uploaded_to=criteria.uploaded_to,
                    sort_by=criteria.sort_by,
                    descending=criteria.descending,
                    offset=offset,
                    limit=limit,
                    folder_filter=folder_filter,
                    folder_id=criteria.folder_id,
                    visibility=scope,
                )
            )
            return Slice(items=page.items, total_items=page.total_items)

        result = paginate(fetch, criteria.page, criteria.page_size)
        if access is not None and context is not None and evaluator is not None and (
            evaluator.emergency_accesses
        ):
            self._audit_emergency(
                access, principal, context, evaluator, result.items, correlation_id
            )

        return PagedResult(
            items=with_uploader_names(result.items, self._users, correlation_id),
            page=result.page,
            page_size=result.page_size,
            total_items=result.total_items,
            total_pages=result.total_pages,
        )

    @staticmethod
    def _audit_emergency(
        access: FolderAccess,
        principal: Principal,
        context: AccessContext,
        evaluator: AccessEvaluator,
        records: tuple[FileRecord, ...],
        correlation_id: str | None,
    ) -> None:
        """Arquivos devolvidos pela emergencia vao para a auditoria (ADR-054, item 5)."""

        now = evaluator.now
        for record in records:
            if record.folder_id is None:
                continue
            folder = access.folders.get_folder(record.folder_id)
            if folder is None:
                continue
            decision = access.file_decision(context, folder, record, evaluator)
            access.record_emergency_use(
                principal, decision, record, "searchFiles", correlation_id, now
            )
