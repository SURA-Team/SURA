"""Port de inspecao do conteudo real do arquivo pelos bytes (ADR-023)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from files_api.domain.file import FileContentType


@dataclass(frozen=True, slots=True)
class ContentInspection:
    """O que os bytes dizem do arquivo, sem confiar na extensao nem no `Content-Type`.

    `content_type` e `None` quando os bytes nao sao de nenhum tipo aceito.
    `dimensions_exceeded` indica imagem grande demais ate para ler o cabecalho.
    """

    content_type: FileContentType | None
    width: int = 0
    height: int = 0
    dimensions_exceeded: bool = False


class ContentInspector(Protocol):
    def inspect(self, content: bytes) -> ContentInspection: ...
