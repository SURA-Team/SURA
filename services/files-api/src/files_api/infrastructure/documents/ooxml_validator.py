"""Validacao propria de DOCX, XLSX e PPTX (ADR-053, item 3; pesquisa da SPEC-001, R5).

Com a biblioteca padrao (`zipfile` e `xml.etree.ElementTree`):

- ZIP valido, com `[Content_Types].xml` e a parte principal do tipo declarado;
- sem macro: nem `vbaProject.bin`, nem tipo de conteudo de macro;
- sem entrada criptografada; o arquivo com senha e um conteiner OLE, nao ZIP, e cai na
  recusa do formato;
- limites de descompactacao lidos do diretorio central antes de abrir qualquer parte:
  soma descompactada ate 300 MB, ate 10.000 entradas e razao de compressao ate 200 por
  entrada.

O expat do Python 3.12 ja recusa a expansao de entidades em massa, e o
`[Content_Types].xml` e lido com limite de tamanho. O conteudo nao e reescrito
(ADR-053, item 4).
"""

from __future__ import annotations

import io
import zipfile
from xml.etree import ElementTree

from files_api.application.ports.content_validator import (
    ContentRejectedError,
    VerifiedContent,
)
from files_api.domain.file import FileContentType, RejectionReason

MAX_UNCOMPRESSED_BYTES = 300 * 1024 * 1024
MAX_ENTRIES = 10_000
MAX_COMPRESSION_RATIO = 200
MAX_CONTENT_TYPES_BYTES = 1024 * 1024
CONTENT_TYPES_PART = "[Content_Types].xml"
CONTENT_TYPES_NAMESPACE = "{http://schemas.openxmlformats.org/package/2006/content-types}"

# Tipo de conteudo da parte principal de cada formato declarado.
MAIN_PART_TYPES: dict[FileContentType, str] = {
    FileContentType.DOCX: (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
    ),
    FileContentType.XLSX: (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"
    ),
    FileContentType.PPTX: (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"
    ),
}
MACRO_MARKERS = ("macroenabled", "vbaproject")


class OoxmlValidator:
    def validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        try:
            return self._validate(declared, content)
        except ContentRejectedError:
            raise
        except Exception as exc:
            # Pacote que nao se le ate o fim (descompactacao corrompida, metodo de
            # compressao desconhecido) e recusa: nada e liberado por omissao.
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED) from exc

    def _validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        main_part_type = MAIN_PART_TYPES.get(declared)
        if main_part_type is None:
            raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH)

        try:
            archive = zipfile.ZipFile(io.BytesIO(content))
        except (zipfile.BadZipFile, ValueError) as exc:
            raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH) from exc

        with archive:
            entries = archive.infolist()
            _check_limits(entries)
            names = {entry.filename for entry in entries}
            if any(name.lower().endswith("vbaproject.bin") for name in names):
                raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)

            content_types = _read_content_types(archive, names)
            if any(marker in value.lower() for value in content_types.values() for marker in MACRO_MARKERS):
                raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)

            main_parts = [part for part, kind in content_types.items() if kind == main_part_type]
            if not any(part.lstrip("/") in names for part in main_parts):
                raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH)

        return VerifiedContent(content=content, content_type=declared)


def _check_limits(entries: list[zipfile.ZipInfo]) -> None:
    if len(entries) > MAX_ENTRIES:
        raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)

    total = 0
    for entry in entries:
        # Bit 0 dos flags: entrada criptografada.
        if entry.flag_bits & 0x1:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
        total += entry.file_size
        if entry.compress_size > 0 and entry.file_size / entry.compress_size > MAX_COMPRESSION_RATIO:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
        if entry.compress_size == 0 and entry.file_size > 0:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
    if total > MAX_UNCOMPRESSED_BYTES:
        raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)


def _read_content_types(archive: zipfile.ZipFile, names: set[str]) -> dict[str, str]:
    """Tipos de conteudo declarados por parte (`Override`) e por extensao (`Default`).

    A chave das extensoes e prefixada com `*.` para nao se confundir com uma parte.
    """

    if CONTENT_TYPES_PART not in names:
        raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH)
    if archive.getinfo(CONTENT_TYPES_PART).file_size > MAX_CONTENT_TYPES_BYTES:
        raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)

    try:
        root = ElementTree.fromstring(archive.read(CONTENT_TYPES_PART))
    except (ElementTree.ParseError, zipfile.BadZipFile, RuntimeError) as exc:
        raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED) from exc

    declared: dict[str, str] = {}
    for element in root:
        kind = element.get("ContentType", "")
        if element.tag == f"{CONTENT_TYPES_NAMESPACE}Override":
            declared[element.get("PartName", "")] = kind
        elif element.tag == f"{CONTENT_TYPES_NAMESPACE}Default":
            declared[f"*.{element.get('Extension', '')}"] = kind
    return declared
