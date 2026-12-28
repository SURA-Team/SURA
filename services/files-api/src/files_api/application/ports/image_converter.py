"""Port de conversao de imagem para JPEG."""

from __future__ import annotations

from typing import Protocol


class ImageConverter(Protocol):
    """Converte a imagem recebida em JPEG, sem metadados (ADR-015).

    Levanta `ImageNotConvertibleError` quando o conteudo nao pode ser lido como imagem.
    """

    def to_jpeg(self, content: bytes) -> bytes: ...
