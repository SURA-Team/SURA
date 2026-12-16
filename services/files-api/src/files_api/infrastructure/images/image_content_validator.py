"""Validacao da imagem atras da porta `ContentValidator` (ADR-015 e ADR-023).

A regra e a de antes da SPEC-001, sem mudanca: conteudo real pelos bytes, dimensoes de
ate 8000 px e reprocessamento para JPEG, descartando metadados e carga util embutida.
"""

from __future__ import annotations

from files_api.application.errors import ImageNotConvertibleError
from files_api.application.ports.content_inspector import ContentInspector
from files_api.application.ports.content_validator import (
    ContentRejectedError,
    VerifiedContent,
)
from files_api.application.ports.image_converter import ImageConverter
from files_api.domain.file import (
    MAX_IMAGE_DIMENSION_PX,
    FileContentType,
    RejectionReason,
)


class ImageContentValidator:
    def __init__(self, inspector: ContentInspector, converter: ImageConverter) -> None:
        self._inspector = inspector
        self._converter = converter

    def validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        inspection = self._inspector.inspect(content)
        if inspection.dimensions_exceeded:
            raise ContentRejectedError(RejectionReason.DIMENSIONS_EXCEEDED)
        if inspection.content_type is not declared:
            raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH)
        if max(inspection.width, inspection.height) > MAX_IMAGE_DIMENSION_PX:
            raise ContentRejectedError(RejectionReason.DIMENSIONS_EXCEEDED)

        try:
            jpeg = self._converter.to_jpeg(content)
        except ImageNotConvertibleError as exc:
            raise ContentRejectedError(RejectionReason.NOT_CONVERTIBLE) from exc

        return VerifiedContent(content=jpeg, content_type=FileContentType.JPEG)
