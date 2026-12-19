"""Emissao da URL assinada de leitura do conteudo do arquivo."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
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
from files_api.domain.file import PROFILE_LINK_TYPE, FileRecord, FileStatus
from files_api.domain.permissions import FILES_READ, Principal

if TYPE_CHECKING:
    from files_api.application.folder_access import FolderAccess


def readable_by_folder_rule(
    folder_access: FolderAccess | None,
    principal: Principal,
    records: Sequence[FileRecord],
    correlation_id: str | None,
    operation: str,
) -> list[FileRecord]:
    """Tira do lote o arquivo de pasta que a pessoa nao acessa; a negacao nao e erro.

    O contexto de quem consulta e montado uma vez, e so quando ha arquivo de pasta. Sem a
    `FolderAccess`, o arquivo de pasta fica de fora (ADR-007).
    """

    if all(record.folder_id is None for record in records):
        return list(records)
    if folder_access is None:
        return [record for record in records if record.folder_id is None]

    now = folder_access.clock()
    context = folder_access.context(principal, correlation_id)
    evaluator = folder_access.evaluator(context, now)
    allowed: list[FileRecord] = []
    for record in records:
        if record.folder_id is not None:
            folder = folder_access.folders.get_folder(record.folder_id)
            if folder is None:
                continue
            decision = folder_access.file_decision(context, folder, record, evaluator)
            if not decision.allowed:
                continue
            folder_access.record_emergency_use(
                principal, decision, record, operation, correlation_id, now
            )
        allowed.append(record)
    return allowed


@dataclass(frozen=True, slots=True)
class FileReadUrl:
    """URL de leitura de um arquivo do lote (`FileReadUrlItem`)."""

    file_id: str
    signed: SignedUrl


class FileReadUrlService:
    """URL de leitura de 15 minutos, so para arquivo liberado (ADR-015 e ADR-023).

    Atende tres operacoes do contrato:

    - `issueFileReadUrl`, de consumo interno, por `issue`: o servico consumidor
      autoriza o proprio recurso antes de chamar, e por isso nao ha verificacao de
      permissao;
    - `getFilePreviewUrl`, a pre-visualizacao pedida pelo proprio usuario, por
      `issue_preview`: exige `files.files.read`, resolvida pela Auth API, com o mesmo
      `ReadUrl` e as mesmas recusas;
    - `getFileReadUrls`, o lote das listas do aplicativo, por `issue_batch`: cada arquivo
      segue a regra da finalidade e a de pasta (SPEC-002), e o que a pessoa nao pode
      receber so nao volta.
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

    def issue_batch(
        self,
        principal: Principal,
        file_ids: Sequence[str],
        correlation_id: str | None = None,
    ) -> list[FileReadUrl]:
        """URLs dos arquivos que a pessoa pode receber, na ordem pedida (SPEC-001, R9).

        Inexistente, removido, em verificacao ou nao visivel: fica de fora, sem erro, para
        que a resposta nao revele a situacao do arquivo. O repetido volta uma vez. Uma
        consulta aos arquivos por lote, e a assinatura e local.

        O arquivo de pasta so volta para quem o acessa (ADR-054, item 9), inclusive para
        quem o enviou. Com Usuarios ou Estrutura fora, so ficam de fora os que dependiam
        deles.
        """

        unique_ids = list(dict.fromkeys(file_ids))
        found = self._repository.get_batch(unique_ids, PROFILE_LINK_TYPE)
        can_read_library = principal.has_unrestricted(FILES_READ)

        readable = [
            item.record
            for file_id in unique_ids
            if (item := found.get(file_id)) is not None
            and item.record.readable_in_batch(
                principal.user_id,
                can_read_library=can_read_library,
                profile_link_active=item.linked,
            )
        ]
        allowed = readable_by_folder_rule(
            self._folder_access, principal, readable, correlation_id, "getFileReadUrls"
        )

        return [
            FileReadUrl(record.file_id, self._read_url_signer.sign_read(record.storage_key))
            for record in allowed
        ]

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
