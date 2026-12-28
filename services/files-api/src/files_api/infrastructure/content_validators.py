"""Validadores de conteudo por familia de tipo, usados pela quarentena (ADR-053)."""

from __future__ import annotations

from files_api.application.ports.content_validator import ContentValidator
from files_api.domain.file import ContentFamily
from files_api.infrastructure.documents import DocumentContentValidator
from files_api.infrastructure.images import (
    ImageContentValidator,
    PillowContentInspector,
    PillowJpegConverter,
)
from files_api.infrastructure.media import Mp4AudioValidator


def default_content_validators() -> dict[ContentFamily, ContentValidator]:
    return {
        ContentFamily.IMAGE: ImageContentValidator(PillowContentInspector(), PillowJpegConverter()),
        ContentFamily.DOCUMENT: DocumentContentValidator(),
        ContentFamily.AUDIO: Mp4AudioValidator(),
    }
