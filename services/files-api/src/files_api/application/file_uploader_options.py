"""Opcoes do filtro "Responsavel pelo envio" (`getFileUploaderOptions`, SPEC-001, FR-020)."""

from __future__ import annotations

from dataclasses import dataclass

from files_api.application.errors import PermissionDeniedError
from files_api.application.file_search_service import (
    SEARCHABLE_PURPOSE,
    SEARCHABLE_STATUS,
)
from files_api.application.pagination import PagedResult, Slice, paginate
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.user_directory import UserDirectory
from files_api.domain.permissions import FILES_READ, Principal


@dataclass(frozen=True, slots=True)
class FileUploader:
    """Pessoa que enviou ao menos um arquivo da busca; sem nome se Usuarios nao o informa."""

    user_id: str
    name: str | None = None


class FileUploaderOptions:
    """Quem enviou os arquivos que `searchFiles` devolveria a quem consulta (R7).

    A ordem e a do envio mais recente de cada pessoa, para que a pagina nao dependa dos
    nomes, que sao de outro servico. Os nomes vem de uma consulta por pagina.
    """

    def __init__(self, repository: FileRepository, users: UserDirectory) -> None:
        self._repository = repository
        self._users = users

    def find_page(
        self,
        principal: Principal,
        page: int,
        page_size: int,
        correlation_id: str | None,
    ) -> PagedResult[FileUploader]:
        if not principal.has_unrestricted(FILES_READ):
            raise PermissionDeniedError(FILES_READ)

        def fetch(offset: int, limit: int) -> Slice[str]:
            found = self._repository.list_uploaders(
                SEARCHABLE_STATUS, SEARCHABLE_PURPOSE, offset, limit
            )
            return Slice(items=found.user_ids, total_items=found.total_items)

        result = paginate(fetch, page, page_size)
        names = self._users.names_by_id(result.items, correlation_id) if result.items else {}

        return PagedResult(
            items=tuple(
                FileUploader(user_id=user_id, name=names.get(user_id)) for user_id in result.items
            ),
            page=result.page,
            page_size=result.page_size,
            total_items=result.total_items,
            total_pages=result.total_pages,
        )
