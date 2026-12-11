"""Tipos e tamanhos aceitos no envio, por finalidade e por ambiente (SPEC-001).

A tabela e a da secao "Finalidades, tipos e tamanhos" do contrato de Arquivos:

| Finalidade | Imagem | Documento | Audio |
|---|---|---|---|
| `general` | Ate 10 MB | Ate 25 MB | Nao |
| `propertyPhoto` | Ate 10 MB | Nao | Nao |
| `profilePhoto` | Ate 10 MB | Nao | Nao |
| `chatAttachment` | Ate 10 MB | Ate 25 MB | Ate 25 MB e 5 minutos |

Fontes: ADR-015 (imagem), ADR-053 e `DEC-005` (documento e audio) e ADR-054, item 6
(anexo do Chat). Documento e audio so entram onde ha varredura antimalware configurada
(`FILES_SCAN_BACKEND`), pelo ADR-053, item 2: a varredura simulada so e aceita em
`local` e `test`, entao nos demais ambientes so o antivirus real os libera.

O modulo e puro dominio, sem HTTP nem banco: a mesma regra serve a validacao do
`createFile` e a `getFileUploadPolicy`, que o aplicativo usa para mostrar os formatos e
conferir antes de enviar (SPEC-001, FR-002 e FR-005).
"""

from __future__ import annotations

from dataclasses import dataclass

from files_api.domain.file import (
    MAX_DOCUMENT_SIZE_BYTES,
    MAX_SIZE_BYTES,
    ContentFamily,
    FileContentType,
    FilePurpose,
    NewFile,
)

# Duracao maxima do audio do Chat: 5 minutos (`DEC-005` q3 e ADR-053).
MAX_AUDIO_DURATION_SECONDS = 300

FAMILY_MAX_SIZE_BYTES: dict[ContentFamily, int] = {
    ContentFamily.IMAGE: MAX_SIZE_BYTES,
    ContentFamily.DOCUMENT: MAX_DOCUMENT_SIZE_BYTES,
    ContentFamily.AUDIO: MAX_DOCUMENT_SIZE_BYTES,
}

PURPOSE_FAMILIES: dict[FilePurpose, tuple[ContentFamily, ...]] = {
    FilePurpose.GENERAL: (ContentFamily.IMAGE, ContentFamily.DOCUMENT),
    FilePurpose.PROFILE_PHOTO: (ContentFamily.IMAGE,),
    FilePurpose.PROPERTY_PHOTO: (ContentFamily.IMAGE,),
    FilePurpose.CHAT_ATTACHMENT: (
        ContentFamily.IMAGE,
        ContentFamily.DOCUMENT,
        ContentFamily.AUDIO,
    ),
}

# Familias que so sao aceitas com varredura antimalware configurada (ADR-053, item 2).
SCAN_REQUIRED_FAMILIES = frozenset({ContentFamily.DOCUMENT, ContentFamily.AUDIO})

# Finalidade que exige nome no envio (decisao tecnica do Tech Lead de 2026-12-09, T4).
NAME_REQUIRED_PURPOSES = frozenset({FilePurpose.GENERAL})


@dataclass(frozen=True, slots=True)
class TypeLimit:
    """Tipo aceito numa finalidade, com o tamanho maximo e, no audio, a duracao."""

    content_type: FileContentType
    max_size_bytes: int
    max_duration_seconds: int | None = None


@dataclass(frozen=True, slots=True)
class UploadPolicy:
    """Politica de envio do ambiente em que o servico roda.

    `scan_configured` indica se ha varredura antimalware configurada
    (`FILES_SCAN_BACKEND` nao vazio).
    """

    scan_configured: bool

    def types_for(self, purpose: FilePurpose) -> tuple[TypeLimit, ...]:
        """Tipos aceitos na finalidade, na ordem de `FileContentType`."""

        families = self._families_for(purpose)
        return tuple(
            _type_limit(content_type)
            for content_type in FileContentType
            if content_type.family in families
        )

    def limit_for(self, purpose: FilePurpose, content_type: FileContentType) -> TypeLimit | None:
        """Limite do tipo na finalidade, ou `None` se o tipo nao e aceito nela."""

        if content_type.family not in self._families_for(purpose):
            return None
        return _type_limit(content_type)

    def rejected_field(self, data: NewFile) -> str | None:
        """Campo do `createFile` que a politica recusa, ou `None` se tudo e aceito.

        A ordem e a da tabela de validacoes do contrato: tipo, tamanho e nome.
        """

        limit = self.limit_for(data.purpose, data.content_type)
        if limit is None:
            return "contentType"
        if data.size_bytes > limit.max_size_bytes:
            return "sizeBytes"
        if data.purpose in NAME_REQUIRED_PURPOSES and data.name is None:
            return "name"
        return None

    def _families_for(self, purpose: FilePurpose) -> tuple[ContentFamily, ...]:
        return tuple(
            family
            for family in PURPOSE_FAMILIES[purpose]
            if self.scan_configured or family not in SCAN_REQUIRED_FAMILIES
        )


def _type_limit(content_type: FileContentType) -> TypeLimit:
    family = content_type.family
    return TypeLimit(
        content_type=content_type,
        max_size_bytes=FAMILY_MAX_SIZE_BYTES[family],
        max_duration_seconds=(
            MAX_AUDIO_DURATION_SECONDS if family is ContentFamily.AUDIO else None
        ),
    )
