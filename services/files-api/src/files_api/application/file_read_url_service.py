"""Emissao da URL assinada de leitura do conteudo do arquivo."""

from __future__ import annotations

from typing import TYPE_CHECKING

from files_api.application.errors import (
    FileInQuarantineError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.file_query_service import check_folder_rule
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.read_url_signer import ReadUrlSigner
from files_api.application.ports.upload_url_signer import SignedUrl
from files_api.domain.file import FileRecord, FileStatus
from files_api.domain.permissions import FILES_READ, Principal

if TYPE_CHECKING:
    from files_api.application.folder_access import FolderAccess


class FileReadUrlService:
    """URL de leitura de 15 minutos, so para arquivo liberado (ADR-015 e ADR-023).

    Atende duas operacoes do contrato, com o mesmo `ReadUrl` e as mesmas recusas:

    - `issueFileReadUrl`, de consumo interno, por `issue`: o servico consumidor
      autoriza o proprio recurso antes de chamar, e por isso nao ha verificacao de
      permissao;
    - `getFilePreviewUrl`, a pre-visualizacao pedida pelo proprio usuario, por
      `issue_preview`: exige `files.files.read`, resolvida pela Auth API.
    """

    def __init__(
        self,
        repository: FileRepository,
        read_url_signer: ReadUrlSigner,
        folder_access: FolderAccess | None = None,
    ) -> None:
        self._repository = repository
        self._read_url_signer = read_url_signer
        self._folder_access = folder_access

    def issue_preview(
        self,
        principal: Principal,
        file_id: str,
        correlation_id: str | None = None,
    ) -> SignedUrl:
        """URL de leitura para o usuario autenticado (FEAT-ARQ-002).

        Mesma regra de visualizacao do `FileQueryService`. A permissao vem antes da
        busca: sem ela, a resposta nao revela se o arquivo existe nem a situacao dele.
        A foto de perfil de outra pessoa e recusada antes da verificacao de quarentena,
        para que a resposta tambem nao revele a situacao dela.
        """

        if not principal.has_unrestricted(FILES_READ):
            raise PermissionDeniedError(FILES_READ)

        record = self._find_with_content(file_id)

        if not record.is_visible_to(principal.user_id):
            raise PermissionDeniedError(FILES_READ)

        # SPEC-002: o arquivo de pasta exige o acesso a ele, antes da quarentena, para a
        # resposta nao revelar a situacao do arquivo que a pessoa nao acessa.
        check_folder_rule(
            self._folder_access, principal, record, correlation_id, "getFilePreviewUrl"
        )
        return self._sign_released(record)

    def issue(self, file_id: str) -> SignedUrl:
        return self._sign_released(self._find_with_content(file_id))

    def _find_with_content(self, file_id: str) -> FileRecord:
        record = self._repository.get_by_id(file_id)

        # Removido nao tem conteudo a servir: responde como inexistente.
        if record is None or record.status is FileStatus.REMOVED:
            raise StoredFileNotFoundError

        return record

    def _sign_released(self, record: FileRecord) -> SignedUrl:
        if record.status is FileStatus.QUARANTINED:
            raise FileInQuarantineError

        return self._read_url_signer.sign_read(record.storage_key)
