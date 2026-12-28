"""Consulta do detalhe do arquivo."""

from __future__ import annotations

from typing import TYPE_CHECKING

from files_api.application.errors import (
    FolderAccessDeniedError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.user_directory import UserDirectory
from files_api.application.uploader_names import FileView, with_uploader_names
from files_api.domain.access import DenialReason
from files_api.domain.file import FileRecord
from files_api.domain.permissions import FILES_READ, Principal

if TYPE_CHECKING:
    from files_api.application.folder_access import FolderAccess


class FileQueryService:
    """Detalhe do arquivo (`getFile`), com os dados da FEAT-ARQ-001.

    A consulta e atendida em qualquer situacao, inclusive em quarentena e removido,
    para que o cliente mostre que o arquivo esta em verificacao ou foi removido. Ela
    nao entrega conteudo nem URL de leitura.

    Quem pode visualizar: enquanto as permissoes por pasta (FEAT-ARQ-005, recorte
    `posterior`) nao existem, `files.files.read` sem escopo da acesso a qualquer
    arquivo da biblioteca; a foto de perfil, a foto da propriedade e o anexo do Chat, so
    quem enviou visualiza (`FileRecord.is_visible_to`, SPEC-001).

    SPEC-002 (ADR-054, item 9): o arquivo de pasta so e visualizado por quem o acessa,
    pela `FolderAccess`. Sem ela configurada, o arquivo de pasta e negado (ADR-007).

    O nome de quem enviou vem do Servico de Usuarios a cada resposta (R6).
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

    def get(
        self, principal: Principal, file_id: str, correlation_id: str | None = None
    ) -> FileView:
        # A permissao vem antes da busca: sem ela, a resposta nao revela se o arquivo
        # existe.
        if not principal.has_unrestricted(FILES_READ):
            raise PermissionDeniedError(FILES_READ)

        record = self._repository.get_by_id(file_id)
        if record is None:
            raise StoredFileNotFoundError

        if not record.is_visible_to(principal.user_id):
            raise PermissionDeniedError(FILES_READ)

        check_folder_rule(self._folder_access, principal, record, correlation_id, "getFile")
        [view] = with_uploader_names([record], self._users, correlation_id)
        return view


def check_folder_rule(
    folder_access: FolderAccess | None,
    principal: Principal,
    record: FileRecord,
    correlation_id: str | None,
    operation: str,
) -> None:
    """Regra de pasta das leituras (ADR-054, item 9); fora de pastas, nada muda."""

    if record.folder_id is None:
        return
    if folder_access is None:
        raise FolderAccessDeniedError(DenialReason.FOLDER_ACCESS.value)
    folder_access.check_file(principal, record, correlation_id, operation)
