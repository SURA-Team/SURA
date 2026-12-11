"""Casos de uso do Servico de Arquivos."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from files_api.application.errors import InvalidFileInputError, PermissionDeniedError
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.permission_resolver import AccessTokenRejectedError
from files_api.application.ports.upload_url_signer import SignedUrl, UploadUrlSigner
from files_api.domain.file import FileRecord, NewFile
from files_api.domain.permissions import Principal, create_permission_for
from files_api.domain.upload_policy import UploadPolicy

# Sem configuracao, so imagem: documento e audio exigem varredura configurada (ADR-053).
IMAGES_ONLY_POLICY = UploadPolicy(scan_configured=False)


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
        policy: UploadPolicy = IMAGES_ONLY_POLICY,
    ) -> None:
        self._repository = repository
        self._upload_url_signer = upload_url_signer
        self._file_id_factory = file_id_factory
        self._clock = clock
        self._policy = policy

    def create(self, principal: Principal, data: NewFile) -> FileUploadView:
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
