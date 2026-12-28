"""Port de persistencia dos registros de arquivo."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Protocol

from files_api.application.ports.visibility import VisibilityScope
from files_api.domain.file import (
    FileContentType,
    FileLink,
    FilePurpose,
    FileRecord,
    FileStatus,
)


class FileSortBy(str, Enum):
    """Campos de ordenacao da busca (`sortBy` do `searchFiles`)."""

    NAME = "name"
    UPLOADED_AT = "uploadedAt"


class FolderFilter(str, Enum):
    """Alcance da busca nas pastas (`folderId` e `withoutFolder` do `searchFiles`)."""

    ANY = "any"
    IN_FOLDER = "inFolder"
    WITHOUT_FOLDER = "withoutFolder"


@dataclass(frozen=True, slots=True)
class FileSearch:
    """Filtros, ordenacao e fatia da busca de arquivos (FEAT-ARQ-007).

    `status` e `excluded_purposes` sao as regras de quem aparece na busca, definidas
    pelo servico; os demais filtros vem do usuario. `uploaded_from` e inclusivo e
    `uploaded_to`, exclusivo. Empates na ordenacao sao desfeitos pelo identificador,
    no mesmo sentido, e arquivos sem nome ficam por ultimo na ordenacao por nome.
    """

    status: FileStatus
    excluded_purposes: frozenset[FilePurpose]
    search_text: str | None
    content_type: FileContentType | None
    uploaded_by_id: str | None
    uploaded_from: datetime | None
    uploaded_to: datetime | None
    sort_by: FileSortBy
    descending: bool
    offset: int
    limit: int
    # SPEC-002: o arquivo de pasta so aparece para quem o acessa (ADR-054, item 9). Sem
    # `visibility`, nenhum arquivo de pasta aparece (*fail closed*).
    folder_filter: FolderFilter = FolderFilter.ANY
    folder_id: str | None = None
    visibility: VisibilityScope | None = None


@dataclass(frozen=True, slots=True)
class FilePage:
    """Fatia da busca e o total de arquivos que atendem aos filtros."""

    items: tuple[FileRecord, ...]
    total_items: int


@dataclass(frozen=True, slots=True)
class UploaderPage:
    """Fatia de quem enviou arquivos e o total de pessoas."""

    user_ids: tuple[str, ...]
    total_items: int


@dataclass(frozen=True, slots=True)
class BatchFile:
    """Arquivo lido em lote e se ele tem vinculo vigente do tipo pedido."""

    record: FileRecord
    linked: bool


class FileRepository(Protocol):
    """Persistencia dos registros de arquivo no banco do servico (ADR-001)."""

    def save(self, record: FileRecord) -> None: ...

    def get_by_id(self, file_id: str) -> FileRecord | None: ...

    def search(self, query: FileSearch) -> FilePage:
        """Fatia pedida da busca e o total de arquivos que atendem aos filtros.

        `search_text` procura no nome sem diferenciar maiusculas de minusculas, e os
        caracteres curinga do texto sao tratados como literais.
        """
        ...

    def get_batch(self, file_ids: Sequence[str], link_type: str) -> dict[str, BatchFile]:
        """Arquivos encontrados, por identificador, numa unica consulta ao banco.

        `linked` indica se o arquivo tem algum vinculo com `resource_type` igual a
        `link_type`.
        """
        ...

    def list_uploaders(
        self,
        status: FileStatus,
        purpose: FilePurpose,
        offset: int,
        limit: int,
        visibility: VisibilityScope | None = None,
    ) -> UploaderPage:
        """Quem enviou arquivos com a situacao e a finalidade dadas, uma vez cada pessoa.

        Do envio mais recente de cada pessoa para o mais antigo; o empate e desfeito pelo
        identificador. So contam os arquivos fora de pastas e os de pasta que `visibility`
        acessa (SPEC-002); sem `visibility`, so os fora de pastas.
        """
        ...

    def add_link(self, link: FileLink) -> bool:
        """Grava o vinculo e indica se o arquivo aceitou o vinculo.

        Devolve `False`, sem gravar, quando o arquivo nao existe ou ja foi removido.
        A conferencia e a gravacao acontecem com o registro bloqueado, para nao
        cruzar com a rotina de orfaos. Repetir o mesmo vinculo nao cria outro.
        """
        ...

    def remove_link(
        self,
        file_id: str,
        resource_type: str,
        resource_id: str,
        unlinked_at: datetime,
    ) -> bool:
        """Remove o vinculo e indica se ele existia.

        Na mesma transacao, quando o vinculo existia, recomeca a janela do orfao
        gravando so `unlinked_at` e `updated_at`: as demais colunas do registro nao
        sao tocadas.
        """
        ...

    def has_links(self, file_id: str) -> bool: ...

    def list_orphans(self, unlinked_before: datetime) -> list[FileRecord]:
        """Arquivos nao removidos, sem vinculo e com `unlinked_at` antes do instante dado.

        O limite e exclusivo: o ADR-015 remove o que ficou sem vinculo por *mais* de
        24 horas.
        """
        ...

    def list_awaiting_verification(self) -> list[FileRecord]:
        """Arquivos em quarentena ainda sem varredura pedida (ADR-023)."""
        ...

    def list_scan_expired(self, requested_before: datetime) -> list[FileRecord]:
        """Arquivos em quarentena com varredura pedida antes do instante dado.

        O limite e exclusivo, como na rotina de orfaos.
        """
        ...

    def transition(
        self,
        file_id: str,
        decide: Callable[[FileRecord], FileRecord | None],
    ) -> FileRecord | None:
        """Muda o registro com ele bloqueado, a partir da situacao atual no banco.

        `decide` recebe o registro como esta agora e devolve o novo registro, ou `None`
        para nao mudar nada. Efeitos no armazenamento feitos dentro de `decide`
        acontecem com o registro bloqueado; se `decide` levantar, o registro nao muda.
        Devolve o registro gravado, ou `None` se nada mudou ou o arquivo nao existe.
        """
        ...

    def remove_orphan(
        self,
        file_id: str,
        unlinked_before: datetime,
        removed_at: datetime,
        delete_content: Callable[[str], None],
    ) -> bool:
        """Remove o arquivo se ele ainda for orfao, e indica se removeu.

        Com o registro bloqueado, confere de novo as condicoes de `list_orphans`,
        chama `delete_content` com a chave do objeto e marca o registro `removed`.
        Um vinculo concorrente espera o bloqueio e encontra o arquivo ja removido.
        Se `delete_content` falhar, a excecao sobe e o registro nao muda.
        """
        ...
