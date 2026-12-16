"""Validacao propria de TXT e CSV (ADR-053, item 3; pesquisa da SPEC-001, R5).

Decodificacao UTF-8 estrita, com ou sem BOM, e nenhum byte nulo. O conteudo nao e
reescrito (ADR-053, item 4).
"""

from __future__ import annotations

from files_api.application.ports.content_validator import (
    ContentRejectedError,
    VerifiedContent,
)
from files_api.domain.file import FileContentType, RejectionReason


class TextValidator:
    def validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        if b"\x00" in content:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
        try:
            content.decode("utf-8-sig", errors="strict")
        except UnicodeDecodeError as exc:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED) from exc

        return VerifiedContent(content=content, content_type=declared)
