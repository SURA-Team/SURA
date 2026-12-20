"""Port do vinculo da foto da propriedade no Servico de Arquivos (TASK-ORG-022, ADR-015).

Enquanto o arquivo tiver vinculo, a rotina de orfaos do ADR-015 nao o remove. O
`org-api` registra o vinculo (`linkFile`) ao salvar o `photoFileId` e o desfaz
(`unlinkFile`) quando a foto e trocada ou retirada.
"""

from __future__ import annotations

from typing import Protocol

# Motivos da falha, levados ao log estruturado e a auditoria.
FILE_NOT_FOUND = "file_not_found"
FILES_API_UNAVAILABLE = "files_api_unavailable"


class PhotoFileLinkError(Exception):
    """O Servico de Arquivos nao registrou o vinculo ou o desvinculo."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class PhotoFileLinks(Protocol):
    """Vinculos entre a propriedade e o arquivo da foto no Servico de Arquivos."""

    def link(self, file_id: str, property_id: str) -> None:
        """Registra que a propriedade usa o arquivo (`linkFile`, idempotente).

        Lanca PhotoFileLinkError com `FILE_NOT_FOUND` quando o arquivo nao existe ou foi
        removido, e com `FILES_API_UNAVAILABLE` quando o servico nao responde.
        """
        ...

    def unlink(self, file_id: str, property_id: str) -> None:
        """Registra que a propriedade deixou de usar o arquivo (`unlinkFile`, idempotente).

        Lanca PhotoFileLinkError nas mesmas situacoes de `link`.
        """
        ...
