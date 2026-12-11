"""Busca de arquivos (`searchFiles`), da FEAT-ARQ-007 e da TASK-ARQ-004."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from files_api.application.errors import PermissionDeniedError
from files_api.application.pagination import PagedResult, Slice, paginate
from files_api.application.ports.file_repository import (
    FileRepository,
    FileSearch,
    FileSortBy,
)
from files_api.domain.file import FileContentType, FilePurpose, FileRecord, FileStatus
from files_api.domain.permissions import FILES_READ, Principal

# Regras de quem aparece na busca, decididas por Eduardo Kipper:
# - so arquivos liberados: em verificacao e removidos nunca aparecem (2026-10-21);
# - fotos de perfil nunca aparecem, nem para quem as enviou (2026-10-06).
# Na SPEC-001, a busca e a biblioteca: so `general` aparece, e a foto da propriedade e o
# anexo do Chat ficam de fora como a foto de perfil (modelo de dados, "Quem ve cada
# arquivo"; ADR-054, item 6).
SEARCHABLE_STATUS = FileStatus.RELEASED
EXCLUDED_PURPOSES = frozenset(set(FilePurpose) - {FilePurpose.GENERAL})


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


class FileSearchService:
    """Busca paginada nos metadados do Servico de Arquivos (ADR-001).

    Quem pode visualizar segue a regra do `FileQueryService` (decisao de Eduardo
    Kipper em 2026-10-21): `files.files.read` sem escopo visualiza qualquer arquivo,
    exceto a foto de perfil de outra pessoa. Como a busca nunca devolve fotos de perfil,
    todo arquivo devolvido e visivel para quem pode buscar.
    """

    def __init__(self, repository: FileRepository) -> None:
        self._repository = repository

    def search(self, principal: Principal, criteria: FileSearchCriteria) -> PagedResult[FileRecord]:
        if not principal.has_unrestricted(FILES_READ):
            raise PermissionDeniedError(FILES_READ)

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
                )
            )
            return Slice(items=page.items, total_items=page.total_items)

        return paginate(fetch, criteria.page, criteria.page_size)
