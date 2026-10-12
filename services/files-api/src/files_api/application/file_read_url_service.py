"""Emissao da URL assinada de leitura do conteudo do arquivo."""

from __future__ import annotations

from files_api.application.errors import FileInQuarantineError, StoredFileNotFoundError
from files_api.application.ports.file_repository import FileRepository
from files_api.application.ports.read_url_signer import ReadUrlSigner
from files_api.application.ports.upload_url_signer import SignedUrl
from files_api.domain.file import FileStatus


class FileReadUrlService:
    """URL de leitura de 15 minutos, so para arquivo liberado (ADR-015 e ADR-023).

    Atende o `issueFileReadUrl`, de consumo interno: o servico consumidor autoriza o
    proprio recurso antes de chamar, e por isso aqui nao ha verificacao de permissao.
    """

    def __init__(self, repository: FileRepository, read_url_signer: ReadUrlSigner) -> None:
        self._repository = repository
        self._read_url_signer = read_url_signer

    def issue(self, file_id: str) -> SignedUrl:
        record = self._repository.get_by_id(file_id)

        # Removido nao tem conteudo a servir: responde como inexistente.
        if record is None or record.status is FileStatus.REMOVED:
            raise StoredFileNotFoundError

        if record.status is FileStatus.QUARANTINED:
            raise FileInQuarantineError

        return self._read_url_signer.sign_read(record.storage_key)
