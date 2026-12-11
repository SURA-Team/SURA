"""Amostras de documento e de audio geradas no teste, sem arquivo binario no repositorio."""

from __future__ import annotations

import io
import struct
import zipfile

from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, NumberObject, TextStringObject

CONTENT_TYPES_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

MAIN_PARTS = {
    "docx": (
        "/word/document.xml",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml",
    ),
    "xlsx": (
        "/xl/workbook.xml",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml",
    ),
    "pptx": (
        "/ppt/presentation.xml",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml",
    ),
}


# PDF


def pdf(pages: int = 1, javascript: bool = False, attachment: bool = False) -> bytes:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    if javascript:
        writer.add_js("app.alert('oi');")
    if attachment:
        writer.add_attachment("anexo.txt", b"conteudo embutido")
    return _write(writer)


def pdf_with_declared_count(pages: int, declared: int) -> bytes:
    """PDF cujo `/Count` informa um total diferente do real."""

    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    writer.root_object["/Pages"].get_object()[NameObject("/Count")] = NumberObject(declared)
    return _write(writer)


def pdf_with_launch_action() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    action = DictionaryObject(
        {
            NameObject("/S"): NameObject("/Launch"),
            NameObject("/F"): TextStringObject("calc.exe"),
        }
    )
    writer._root_object[NameObject("/OpenAction")] = writer._add_object(action)
    return _write(writer)


def encrypted_pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.encrypt(user_password="segredo", algorithm="AES-128")
    return _write(writer)


def _write(writer: PdfWriter) -> bytes:
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


# OOXML


def ooxml(
    kind: str = "docx",
    *,
    main_part: bool = True,
    macro: bool = False,
    extra: dict[str, bytes] | None = None,
    content_types: bytes | None = None,
) -> bytes:
    part_name, part_type = MAIN_PARTS[kind]
    if macro:
        part_type = part_type.replace(".main+xml", ".macroEnabled.main+xml")
    types = content_types or (
        f'<?xml version="1.0" encoding="UTF-8"?>'
        f'<Types xmlns="{CONTENT_TYPES_NS}">'
        f'<Default Extension="xml" ContentType="application/xml"/>'
        f'<Override PartName="{part_name}" ContentType="{part_type}"/>'
        f"</Types>"
    ).encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", types)
        if main_part:
            archive.writestr(part_name.lstrip("/"), b"<documento/>")
        for name, data in (extra or {}).items():
            archive.writestr(name, data)
    return output.getvalue()


# Audio MPEG-4


def _box(kind: bytes, payload: bytes = b"") -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def _trak(handler: bytes = b"soun", sample: bytes = b"mp4a") -> bytes:
    hdlr = _box(b"hdlr", b"\x00" * 4 + b"\x00" * 4 + handler + b"\x00" * 12)
    stsd = _box(b"stsd", b"\x00" * 4 + struct.pack(">I", 1) + _box(sample, b"\x00" * 28))
    stbl = _box(b"stbl", stsd)
    minf = _box(b"minf", stbl)
    return _box(b"trak", _box(b"mdia", hdlr + minf))


def m4a(
    seconds: float = 30,
    *,
    brand: bytes = b"M4A ",
    tracks: list[bytes] | None = None,
    version: int = 0,
    mdat_bytes: int = 64,
) -> bytes:
    timescale = 1000
    duration = int(seconds * timescale)
    if version == 1:
        mvhd_payload = (
            b"\x01\x00\x00\x00" + b"\x00" * 16 + struct.pack(">IQ", timescale, duration)
        )
    else:
        mvhd_payload = b"\x00" * 4 + b"\x00" * 8 + struct.pack(">II", timescale, duration)
    mvhd = _box(b"mvhd", mvhd_payload + b"\x00" * 80)
    ftyp = _box(b"ftyp", brand + b"\x00\x00\x00\x00" + brand)
    traks = b"".join(tracks if tracks is not None else [_trak()])
    return ftyp + _box(b"moov", mvhd + traks) + _box(b"mdat", b"\x00" * mdat_bytes)


def video_track() -> bytes:
    return _trak(handler=b"vide", sample=b"avc1")


def audio_track(sample: bytes = b"mp4a") -> bytes:
    return _trak(sample=sample)
