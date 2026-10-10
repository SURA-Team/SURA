"""Casos de uso do Servico de Arquivos."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from files_api.application.errors import PermissionDeniedError
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.permission_resolver import AccessTokenRejectedError
from files_api.application.ports.upload_url_signer import SignedUrl, UploadUrlSigner
from files_api.domain.file import FileRecord, NewFile
from files_api.domain.permissions import FILES_CREATE, Principal


def new_file_id() -> str:
    return f"file-{uuid4()}"


def utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class FileUploadView:
    """Registro criado e a URL assinada para o envio do binario (`FileUpload`)."""

    record: FileRecord
    upload_url: SignedUrl


class FileService:
    """Criacao do registro do arquivo, primeira etapa do envio do ADR-015."""

    def __init__(
        self,
        repository: FileRepository,
        upload_url_signer: UploadUrlSigner,
        file_id_factory: Callable[[], str] = new_file_id,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._upload_url_signer = upload_url_signer
        self._file_id_factory = file_id_factory
        self._clock = clock

    def create(self, principal: Principal, data: NewFile) -> FileUploadView:
        """Cria o registro em quarentena e devolve a URL assinada de escrita.

        O tipo e o tamanho ja chegam validados pela API (HTTP 400); a assinatura fixa
        os dois, para que o armazenamento recuse um envio diferente do declarado.
        """

        if not principal.has_unrestricted(FILES_CREATE):
            raise PermissionDeniedError(FILES_CREATE)

        # O responsavel pelo envio e obrigatorio no registro (`uploadedById`). Sem a
        # claim `sub` no token, nao ha a quem atribuir o arquivo: fail closed.
        if principal.user_id is None:
            raise AccessTokenRejectedError

        record = FileRecord.create(
            file_id=self._file_id_factory(),
            data=data,
            uploaded_by_id=principal.user_id,
            now=self._clock(),
        )
        # A assinatura vem antes da gravacao: se ela falhar, nenhum registro fica sem
        # URL de envio.
        upload_url = self._upload_url_signer.sign_upload(
            record.storage_key,
            record.content_type.value,
            record.size_bytes,
        )
        self._repository.save(record)

        return FileUploadView(record=record, upload_url=upload_url)
