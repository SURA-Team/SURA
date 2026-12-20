"""Casos de uso do Servico de Arquivos."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from files_api.application.errors import (
    FileUploadClosedError,
    InvalidFileInputError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.permission_resolver import AccessTokenRejectedError
from files_api.application.ports.upload_url_signer import SignedUrl, UploadUrlSigner
from files_api.application.upload_access import check_can_upload, check_uploader
from files_api.domain.file import FilePurpose, FileRecord, NewFile
from files_api.domain.permissions import Principal, create_permission_for
from files_api.domain.upload_policy import UploadPolicy

if TYPE_CHECKING:
    from files_api.application.folder_access import FolderAccess

# Sem configuracao, so imagem: documento e audio exigem varredura configurada (ADR-053).
IMAGES_ONLY_POLICY = UploadPolicy(scan_configured=False)


def new_file_id() -> str:
    return f"file-{uuid4()}"


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class FileUploadView:
    """Registro do envio e a URL assinada para o envio do binario (`FileUpload`)."""

    record: FileRecord
    upload_url: SignedUrl


class FileService:
    """Criacao do registro do arquivo e da URL de escrita, primeira etapa do ADR-015."""

    def __init__(
        self,
        repository: FileRepository,
        upload_url_signer: UploadUrlSigner,
        file_id_factory: Callable[[], str] = new_file_id,
        clock: Callable[[], datetime] = utc_now,
        policy: UploadPolicy = IMAGES_ONLY_POLICY,
        folder_access: FolderAccess | None = None,
    ) -> None:
        self._folder_access = folder_access
        self._repository = repository
        self._upload_url_signer = upload_url_signer
        self._file_id_factory = file_id_factory
        self._clock = clock
        self._policy = policy

    def create(
        self,
        principal: Principal,
        data: NewFile,
        correlation_id: str | None = None,
    ) -> FileUploadView:
        """Cria o registro em quarentena e devolve a URL assinada de escrita.

        A permissao depende da finalidade (ADR-054, item 4) e vem antes da validacao:
        sem ela, a resposta nao diz o que a politica aceitaria. O tipo aceito na
        finalidade e no ambiente, o limite do tipo e o `name` obrigatorio com `general`
        seguem a politica de envio (SPEC-001; ADR-015 e ADR-053), com HTTP 400. A
        assinatura fixa tipo e tamanho, para que o armazenamento recuse um envio
        diferente do declarado.
        """

        required = create_permission_for(data.purpose)
        if not principal.has_unrestricted(required):
            raise PermissionDeniedError(required)

        # O responsavel pelo envio e obrigatorio no registro (`uploadedById`). Sem a
        # claim `sub` no token, nao ha a quem atribuir o arquivo: fail closed.
        if principal.user_id is None:
            raise AccessTokenRejectedError

        rejected_field = self._policy.rejected_field(data)
        if rejected_field is not None:
            raise InvalidFileInputError(rejected_field)

        # SPEC-002 (`DEC-066` q3): pasta de destino so na biblioteca, com acesso a ela.
        if data.folder_id is not None:
            self._check_destination(principal, data, correlation_id)

        record = FileRecord.create(
            file_id=self._file_id_factory(),
            data=data,
            uploaded_by_id=principal.user_id,
            now=self._clock(),
        )
        # A assinatura vem antes da gravacao: se ela falhar, nenhum registro fica sem
        # URL de envio.
        upload_url = self._sign(record)
        if record.folder_id is not None:
            # Com a pasta bloqueada: a exclusao da pasta vazia e o envio se enfileiram.
            assert self._folder_access is not None
            if not self._folder_access.folders.save_file_in_folder(record):
                raise InvalidFileInputError("folderId")
        else:
            self._repository.save(record)

        return FileUploadView(record=record, upload_url=upload_url)

    def renew_upload_url(self, principal: Principal, file_id: str) -> FileUploadView:
        """Outra URL de escrita para o mesmo registro (`renewFileUploadUrl`, SPEC-001, R2).

        Nao cria nem muda o registro: tipo e tamanho continuam os declarados, e a
        assinatura os fixa de novo. So quem criou o registro, com a permissao da
        finalidade. Levanta `StoredFileNotFoundError` (404) se o registro nao existe e
        `FileUploadClosedError` (409) depois de a verificacao comecar, ou com o arquivo
        liberado ou removido.
        """

        check_can_upload(principal)

        record = self._repository.get_by_id(file_id)
        if record is None:
            raise StoredFileNotFoundError
        check_uploader(principal, record)

        if not record.awaiting_verification:
            raise FileUploadClosedError

        return FileUploadView(record=record, upload_url=self._sign(record))

    def _sign(self, record: FileRecord) -> SignedUrl:
        return self._upload_url_signer.sign_upload(
            record.storage_key,
            record.content_type.value,
            record.size_bytes,
        )

    def _check_destination(
        self, principal: Principal, data: NewFile, correlation_id: str | None
    ) -> None:
        if data.purpose is not FilePurpose.GENERAL or self._folder_access is None:
            raise InvalidFileInputError("folderId")
        assert data.folder_id is not None
        access = self._folder_access
        folder = access.folders.get_folder(data.folder_id)
        if folder is None:
            raise InvalidFileInputError("folderId")
        now = access.clock()
        context = access.context(principal, correlation_id)
        access.require_folder_access(context, folder, access.evaluator(context, now))
