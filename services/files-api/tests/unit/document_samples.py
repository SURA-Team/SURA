"""Amostras de documento e de audio geradas no teste, sem arquivo binario no repositorio."""

from __future__ import annotations

import io
import struct
import zipfile
import zlib

from pypdf import PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    NumberObject,
    TextStringObject,
)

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


def pdf_with_annotation_attachment(with_type: bool = True) -> bytes:
    """Arquivo embutido por anotacao `/FileAttachment`, sem `/EmbeddedFiles`."""

    writer = PdfWriter()
    page = writer.add_blank_page(width=200, height=200)
    embedded = DecodedStreamObject()
    embedded.set_data(b"MZ conteudo embutido")
    if with_type:
        embedded[NameObject("/Type")] = NameObject("/EmbeddedFile")
    spec = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Filespec"),
            NameObject("/F"): TextStringObject("anexo.exe"),
            NameObject("/EF"): DictionaryObject(
                {NameObject("/F"): writer._add_object(embedded)}
            ),
        }
    )
    annotation = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/FileAttachment"),
            NameObject("/Rect"): ArrayObject([FloatObject(0)] * 4),
            NameObject("/FS"): spec,
        }
    )
    page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
    return _write(writer)


def pdf_with_xfa_form() -> bytes:
    """Formulario XFA com script, em `/AcroForm /XFA`."""

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    xfa = DecodedStreamObject()
    xfa.set_data(b'<xdp><script contentType="application/x-javascript">app.alert(1)</script></xdp>')
    writer._root_object[NameObject("/AcroForm")] = DictionaryObject(
        {NameObject("/Fields"): ArrayObject(), NameObject("/XFA"): writer._add_object(xfa)}
    )
    return _write(writer)


def pdf_with_action(action: str) -> bytes:
    """PDF com uma `/OpenAction` do tipo informado (ex.: `/SubmitForm`)."""

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer._root_object[NameObject("/OpenAction")] = writer._add_object(
        DictionaryObject({NameObject("/S"): NameObject(action)})
    )
    return _write(writer)


def pdf_with_object_streams(count: int, decoded_bytes: int) -> bytes:
    """PDF com `count` fluxos de objetos, cada um com `decoded_bytes` descompactado.

    Fluxo de objetos de um objeto so, cheio de espacos: pequeno compactado e grande
    aberto, como num PDF montado para ocupar memoria.
    """

    header = b"0 0 "
    body = header + b"null" + b" " * (decoded_bytes - len(header) - 4)
    compressed = zlib.compress(body, 9)
    refs = " ".join(f"{1000 + i} 0 R" for i in range(count))
    objects = {
        1: f"<< /Type /Catalog /Pages 2 0 R /Extra [ {refs} ] >>".encode(),
        2: b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        3: b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 10 10] >>",
    }
    for i in range(count):
        objects[100 + i] = (
            f"<< /Type /ObjStm /N 1 /First {len(header)} /Filter /FlateDecode "
            f"/Length {len(compressed)} >>\nstream\n".encode()
            + compressed
            + b"\nendstream"
        )

    output = bytearray(b"%PDF-1.7\n")
    entries = {0: (0, 0, 65535)}
    for number, data in objects.items():
        entries[number] = (1, len(output), 0)
        output += f"{number} 0 obj\n".encode() + data + b"\nendobj\n"
    for i in range(count):
        entries[1000 + i] = (2, 100 + i, 0)

    xref_number = 5000
    xref_offset = len(output)
    entries[xref_number] = (1, xref_offset, 0)
    index: list[int] = []
    table = b""
    for number in sorted(entries):
        index += [number, 1]
        table += struct.pack(">BIH", *entries[number])
    output += (
        f"{xref_number} 0 obj\n<< /Type /XRef /Size {xref_number + 1} /Root 1 0 R "
        f"/W [1 4 2] /Index [{' '.join(map(str, index))}] /Length {len(table)} >>"
        "\nstream\n".encode()
        + table
        + b"\nendstream\nendobj\n"
        + f"startxref\n{xref_offset}\n%%EOF\n".encode()
    )
    return bytes(output)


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


def corrupted_ooxml(defect: str) -> bytes:
    """Pacote que abre, mas nao se le: `deflate` corrompido ou metodo desconhecido."""

    data = bytearray(ooxml())
    local = data.find(b"PK\x03\x04")
    if defect == "deflate":
        name_length = int.from_bytes(data[local + 26 : local + 28], "little")
        extra_length = int.from_bytes(data[local + 28 : local + 30], "little")
        start = local + 30 + name_length + extra_length
        data[start : start + 20] = b"\xff" * 20
    else:
        central = data.find(b"PK\x01\x02")
        data[local + 8 : local + 10] = (99).to_bytes(2, "little")
        data[central + 10 : central + 12] = (99).to_bytes(2, "little")
    return bytes(data)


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
