"""Port de validacao do conteudo recebido, um por familia de tipo (ADR-023 e ADR-053).

Cada familia tem a propria validacao, sobre os bytes efetivamente enviados, sem confiar
na extensao nem no `Content-Type`:

- imagem: inspecao, limite de 8000 px e reprocessamento para JPEG (ADR-015 e ADR-023);
- documento: PDF, DOCX, XLSX, PPTX, TXT e CSV, sem reescrita (ADR-053, itens 3 e 4);
- audio: AAC em MPEG-4 de ate 5 minutos, sem reescrita (ADR-053, itens 3 e 4).

O validador devolve o conteudo a verificar e servir, ou recusa com o motivo, que fica
so no registro interno (SPEC-001, FR-012).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from files_api.domain.file import FileContentType, RejectionReason


@dataclass(frozen=True, slots=True)
class VerifiedContent:
    """Conteudo aprovado na validacao: o que vai a varredura e, se aprovado, e servido."""

    content: bytes
    content_type: FileContentType


class ContentRejectedError(Exception):
    """O conteudo nao passou na validacao da familia do tipo."""

    def __init__(self, reason: RejectionReason) -> None:
        super().__init__(reason.value)
        self.reason = reason


class ContentValidator(Protocol):
    def validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        """Valida o conteudo contra o tipo declarado; levanta `ContentRejectedError`."""
        ...
