"""Vinculo do arquivo aos recursos dos servicos consumidores.

O vinculo e o que separa o arquivo em uso do orfao do ADR-015. As operacoes seguem o
contrato de Arquivos (`linkFile` e `unlinkFile`), aprovado na revisao tecnica da
TASK-ARQ-001. O vinculo com a mensagem do Chat (`chatMessage`) exige o autor da mensagem
(`authorUserId`, ADR-054, item 11; SPEC-029, R10).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from files_api.application.errors import InvalidFileInputError, StoredFileNotFoundError
from files_api.application.file_service import utc_now
from files_api.application.ports.file_repository import FileRepository
from files_api.domain.file import CHAT_MESSAGE_LINK_TYPE, FileLink, FilePurpose

AUTHOR_USER_ID_FIELD = "authorUserId"


class FileLinkService:
    """Cria e remove vinculos de forma idempotente, para permitir retentativa."""

    def __init__(
        self,
        repository: FileRepository,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._clock = clock

    def link(
        self,
        file_id: str,
        resource_type: str,
        resource_id: str,
        author_user_id: str | None = None,
    ) -> None:
        # `authorUserId` so vale para `chatMessage`; nos demais tipos e ignorado.
        if resource_type == CHAT_MESSAGE_LINK_TYPE:
            self._check_chat_author(file_id, author_user_id)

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

    def _check_chat_author(self, file_id: str, author_user_id: str | None) -> None:
        """So o anexo do Chat enviado pelo autor da mensagem e vinculado a ela.

        O que nao atende recebe a resposta do arquivo inexistente, sem revelar que o
        arquivo existe (ADR-054, item 11). Finalidade e autor sao fixados na criacao,
        entao a conferencia antes do bloqueio do `add_link` nao cruza com outra escrita.
        """

        if not author_user_id:
            raise InvalidFileInputError(AUTHOR_USER_ID_FIELD)

        record = self._repository.get_by_id(file_id)
        if (
            record is None
            or record.purpose is not FilePurpose.CHAT_ATTACHMENT
            or record.uploaded_by_id != author_user_id
        ):
            raise StoredFileNotFoundError
