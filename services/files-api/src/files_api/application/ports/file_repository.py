"""Port de persistencia dos registros de arquivo."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Protocol

from files_api.domain.file import FileLink, FileRecord


class FileRepository(Protocol):
    """Persistencia dos registros de arquivo no banco do servico (ADR-001)."""

    def save(self, record: FileRecord) -> None: ...

    def get_by_id(self, file_id: str) -> FileRecord | None: ...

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
