"""Vinculo do arquivo aos recursos dos servicos consumidores.

O vinculo e o que separa o arquivo em uso do orfao do ADR-015. O contrato aprovado de
Arquivos ainda nao declara como o consumidor informa o vinculo; estas operacoes
seguem a proposta enviada para aprovacao no pull request da TASK-ARQ-001.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from files_api.application.errors import StoredFileNotFoundError
from files_api.application.file_service import utc_now
from files_api.application.ports.file_repository import FileRepository
from files_api.domain.file import FileLink, FileStatus


class FileLinkService:
    """Cria e remove vinculos de forma idempotente, para permitir retentativa."""

    def __init__(
        self,
        repository: FileRepository,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._clock = clock

    def link(self, file_id: str, resource_type: str, resource_id: str) -> None:
        record = self._repository.get_by_id(file_id)

        # Arquivo removido nao tem conteudo: vincula-lo deixaria o recurso apontando
        # para nada.
        if record is None or record.status is FileStatus.REMOVED:
            raise StoredFileNotFoundError

        self._repository.add_link(
            FileLink(
                file_id=file_id,
                resource_type=resource_type,
                resource_id=resource_id,
                linked_at=self._clock(),
            )
        )

    def unlink(self, file_id: str, resource_type: str, resource_id: str) -> None:
        record = self._repository.get_by_id(file_id)
        if record is None:
            raise StoredFileNotFoundError

        if self._repository.remove_link(file_id, resource_type, resource_id):
            # A janela do orfao recomeca na remocao: um arquivo que deixa de ser usado
            # tem as mesmas 24 horas de um recem-enviado.
            self._repository.save(record.unlinked(self._clock()))
