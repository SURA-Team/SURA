"""Vinculo do arquivo aos recursos dos servicos consumidores.

O vinculo e o que separa o arquivo em uso do orfao do ADR-015. As operacoes seguem o
contrato de Arquivos (`linkFile` e `unlinkFile`), aprovado na revisao tecnica da
TASK-ARQ-001.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from files_api.application.errors import StoredFileNotFoundError
from files_api.application.file_service import utc_now
from files_api.application.ports.file_repository import FileRepository
from files_api.domain.file import FileLink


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
        # Arquivo removido nao tem conteudo: vincula-lo deixaria o recurso apontando
        # para nada. A conferencia fica no repositorio, com o registro bloqueado, para
        # nao cruzar com a rotina de orfaos.
        linked = self._repository.add_link(
            FileLink(
                file_id=file_id,
                resource_type=resource_type,
                resource_id=resource_id,
                linked_at=self._clock(),
            )
        )
        if not linked:
            raise StoredFileNotFoundError

    def unlink(self, file_id: str, resource_type: str, resource_id: str) -> None:
        if self._repository.get_by_id(file_id) is None:
            raise StoredFileNotFoundError

        # A janela do orfao recomeca na remocao: um arquivo que deixa de ser usado tem
        # as mesmas 24 horas de um recem-enviado. O repositorio remove o vinculo e
        # grava a nova janela na mesma transacao, sem reescrever o resto do registro.
        self._repository.remove_link(file_id, resource_type, resource_id, self._clock())
