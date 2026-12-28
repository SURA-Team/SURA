"""Escolhe a validacao do documento pelo tipo declarado (ADR-053, item 3)."""

from __future__ import annotations

from files_api.application.ports.content_validator import (
    ContentRejectedError,
    ContentValidator,
    VerifiedContent,
)
from files_api.domain.file import FileContentType, RejectionReason
from files_api.infrastructure.documents.ooxml_validator import OoxmlValidator
from files_api.infrastructure.documents.pdf_validator import PdfValidator
from files_api.infrastructure.documents.text_validator import TextValidator


class DocumentContentValidator:
    def __init__(self) -> None:
        ooxml = OoxmlValidator()
        text = TextValidator()
        self._by_type: dict[FileContentType, ContentValidator] = {
            FileContentType.PDF: PdfValidator(),
            FileContentType.DOCX: ooxml,
            FileContentType.XLSX: ooxml,
            FileContentType.PPTX: ooxml,
            FileContentType.TXT: text,
            FileContentType.CSV: text,
        }

    def validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        validator = self._by_type.get(declared)
        if validator is None:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
        return validator.validate(declared, content)
