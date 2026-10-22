"""Consulta do detalhe do arquivo."""

from __future__ import annotations

from files_api.application.errors import PermissionDeniedError, StoredFileNotFoundError
from files_api.application.ports.file_repository import FileRepository
from files_api.domain.file import FileRecord
from files_api.domain.permissions import FILES_READ, Principal


class FileQueryService:
    """Detalhe do arquivo (`getFile`), com os dados da FEAT-ARQ-001.

    A consulta e atendida em qualquer situacao, inclusive em quarentena e removido,
    para que o cliente mostre que o arquivo esta em verificacao ou foi removido. Ela
    nao entrega conteudo nem URL de leitura.

    Quem pode visualizar: enquanto as permissoes por pasta (FEAT-ARQ-005, recorte
    `posterior`) nao existem, `files.files.read` sem escopo da acesso a qualquer
    arquivo, exceto a foto de perfil, que so quem enviou visualiza
    (`FileRecord.is_visible_to`). Decisao provisoria registrada na TASK-ARQ-003, a
    validar na revisao tecnica.
    """

    def __init__(self, repository: FileRepository) -> None:
        self._repository = repository

    def get(self, principal: Principal, file_id: str) -> FileRecord:
        # A permissao vem antes da busca: sem ela, a resposta nao revela se o arquivo
        # existe.
        if not principal.has_unrestricted(FILES_READ):
            raise PermissionDeniedError(FILES_READ)

        record = self._repository.get_by_id(file_id)
        if record is None:
            raise StoredFileNotFoundError

        if not record.is_visible_to(principal.user_id):
            raise PermissionDeniedError(FILES_READ)

        return record
