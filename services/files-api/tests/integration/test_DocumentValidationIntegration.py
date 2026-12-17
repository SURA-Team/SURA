"""Tempo da validacao propria com arquivos de 25 MB (SPEC-001, T049).

Criterio de revisao do ADR-023: a validacao roda no processo do `files-api`, entao o
tempo de um arquivo no limite de 25 MB vai na descricao do PR. Roda com
`FILES_DOCUMENT_TIMING=1`; o tempo sai na saida do pytest (`-s`).
"""

from __future__ import annotations

import io
import os
import time
import zipfile

import pytest
from document_samples import CONTENT_TYPES_NS, MAIN_PARTS, m4a, pdf_with_declared_count
from PIL import Image

from files_api.application.ports.content_validator import ContentRejectedError
from files_api.domain.file import MAX_DOCUMENT_SIZE_BYTES, FileContentType
from files_api.infrastructure.documents.document_validator import (
    DocumentContentValidator,
)
from files_api.infrastructure.media.mp4_audio_validator import Mp4AudioValidator

pytestmark = pytest.mark.skipif(
    os.environ.get("FILES_DOCUMENT_TIMING") != "1",
    reason="Defina FILES_DOCUMENT_TIMING=1 para medir a validacao de 25 MB.",
)

def _pdf_near_limit() -> bytes:
    # Paginas com imagem de ruido, que nao comprime, ate perto de 25 MB.
    page = Image.frombytes("RGB", (1400, 1400), os.urandom(1400 * 1400 * 3))
    best = b""
    for extra_pages in range(60):
        output = io.BytesIO()
        page.save(output, format="PDF", save_all=True, append_images=[page] * extra_pages)
        if output.tell() > MAX_DOCUMENT_SIZE_BYTES:
            break
        best = output.getvalue()
    return best


def _pdf_many_objects() -> bytes:
    # O pior caso medido: 100.000 paginas em branco que declaram uma so. O validador
    # recusa pelo limite de 5.000 paginas, contadas no percurso (plano, M7).
    return pdf_with_declared_count(pages=100_000, declared=1)


def _xlsx_near_limit() -> bytes:
    part_name, part_type = MAIN_PARTS["xlsx"]
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_STORED) as archive:
        archive.writestr(
            "[Content_Types].xml",
            f'<Types xmlns="{CONTENT_TYPES_NS}">'
            f'<Override PartName="{part_name}" ContentType="{part_type}"/></Types>',
        )
        archive.writestr(part_name.lstrip("/"), b"<workbook/>")
        archive.writestr("xl/media/imagem.bin", os.urandom(MAX_DOCUMENT_SIZE_BYTES - 8192))
    return output.getvalue()


def _audio_near_limit() -> bytes:
    # Os dados do audio ficam na caixa `mdat`, que o validador nao le.
    return m4a(seconds=299, mdat_bytes=MAX_DOCUMENT_SIZE_BYTES - 4096)


@pytest.mark.parametrize(
    ("build", "declared", "validator", "accepted"),
    [
        (_pdf_near_limit, FileContentType.PDF, DocumentContentValidator(), True),
        (_pdf_many_objects, FileContentType.PDF, DocumentContentValidator(), False),
        (_xlsx_near_limit, FileContentType.XLSX, DocumentContentValidator(), True),
        (_audio_near_limit, FileContentType.AUDIO_MP4, Mp4AudioValidator(), True),
    ],
    ids=["pdf", "pdf-muitos-objetos", "xlsx", "audio"],
)
def test_TempoDaValidacaoPertoDe25Mb(
    build, declared: FileContentType, validator, accepted: bool
) -> None:
    content = build()
    assert len(content) <= MAX_DOCUMENT_SIZE_BYTES

    started = time.perf_counter()
    if accepted:
        validator.validate(declared, content)
    else:
        with pytest.raises(ContentRejectedError):
            validator.validate(declared, content)
    elapsed = time.perf_counter() - started

    # O PDF tem prazo de 5 s (plano, M7); o tempo de cada tipo vai na descricao do PR.
    print(f"\n{declared.value}: {len(content) / 1_048_576:.1f} MB em {elapsed:.2f} s")
