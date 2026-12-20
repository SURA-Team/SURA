"""Conteudo real do arquivo pelos bytes (ADR-023, TASK-ARQ-002)."""

from __future__ import annotations

import io
import struct
import zlib

import pytest
from image_samples import heic_with_gps, jpeg, png_with_alpha
from PIL import Image

from files_api.domain.file import FileContentType
from files_api.infrastructure.images import PillowContentInspector


def _encode(image_format: str, size: tuple[int, int] = (12, 7)) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", size).save(output, format=image_format)
    return output.getvalue()


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (jpeg(), FileContentType.JPEG),
        (png_with_alpha(), FileContentType.PNG),
        (_encode("WEBP"), FileContentType.WEBP),
        (heic_with_gps(), FileContentType.HEIC),
    ],
)
def test_ReconheceOsTiposAceitosPelosBytes(content: bytes, expected: FileContentType) -> None:
    assert PillowContentInspector().inspect(content).content_type is expected


def test_LeAsDimensoesSemDecodificarOsPixels() -> None:
    inspection = PillowContentInspector().inspect(_encode("PNG", (12, 7)))

    assert (inspection.width, inspection.height) == (12, 7)


@pytest.mark.parametrize(
    "content",
    [b"", b"%PDF-1.7", b"MZ\x90\x00 executavel", _encode("GIF"), _encode("BMP")],
)
def test_ConteudoQueNaoEDeTipoAceitoNaoTemTipo(content: bytes) -> None:
    assert PillowContentInspector().inspect(content).content_type is None


def _png_header_only(width: int, height: int) -> bytes:
    """Assinatura e cabecalho PNG declarando as dimensoes, sem os pixels."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(kind + data).to_bytes(4, "big")
        return len(data).to_bytes(4, "big") + kind + data + crc

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IEND", b"")


def test_ImagemDeDimensoesAbsurdasEIdentificadaPeloCabecalho() -> None:
    # 60000 x 60000 px declarados em poucos bytes: o cabecalho basta para recusar,
    # sem alocar memoria para os pixels.
    inspection = PillowContentInspector().inspect(_png_header_only(60000, 60000))

    assert inspection.dimensions_exceeded


def test_DimensoesAcimaDoLimiteSaoLidasDoCabecalho() -> None:
    inspection = PillowContentInspector().inspect(_png_header_only(8001, 10))

    assert inspection.content_type is FileContentType.PNG
    assert (inspection.width, inspection.height) == (8001, 10)
