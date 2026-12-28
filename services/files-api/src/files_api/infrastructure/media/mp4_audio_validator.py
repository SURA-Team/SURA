"""Validacao propria do audio AAC em MPEG-4 (ADR-053, item 3; pesquisa da SPEC-001, R5).

Leitor de caixas MPEG-4 proprio, pequeno, sem dependencia nova (o `mutagen` e GPL):

- `ftyp` com marca `M4A `, `mp42` ou `isom`, principal ou compativel;
- uma unica trilha (`trak`), de audio (`hdlr` do tipo `soun`), com amostra `mp4a`;
- duracao de `mvhd` (escala de tempo e duracao) de ate 300 segundos (`DEC-005` q3).

O conteudo nao e reescrito (ADR-053, item 4).
"""

from __future__ import annotations

import struct
from collections.abc import Iterator

from files_api.application.ports.content_validator import (
    ContentRejectedError,
    VerifiedContent,
)
from files_api.domain.file import FileContentType, RejectionReason
from files_api.domain.upload_policy import MAX_AUDIO_DURATION_SECONDS

ACCEPTED_BRANDS = frozenset({b"M4A ", b"mp42", b"isom"})
# Caixas-conteiner percorridas ate a descricao da amostra.
_MAX_BOXES = 10_000


class Mp4AudioValidator:
    def validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        try:
            top = list(_boxes(content, 0, len(content)))
        except _MalformedError as exc:
            raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH) from exc

        if not top or top[0][0] != b"ftyp" or not _accepted_brand(content, top[0]):
            raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH)

        try:
            moov = _single(top, b"moov")
            children = list(_boxes(content, moov[1], moov[2]))
            duration_seconds = _duration_seconds(content, _single(children, b"mvhd"))
            tracks = [box for box in children if box[0] == b"trak"]
            if len(tracks) != 1 or not _is_aac_audio_track(content, tracks[0]):
                raise ContentRejectedError(RejectionReason.AUDIO_NOT_ALLOWED)
        except _MalformedError as exc:
            raise ContentRejectedError(RejectionReason.AUDIO_NOT_ALLOWED) from exc

        if duration_seconds > MAX_AUDIO_DURATION_SECONDS:
            raise ContentRejectedError(RejectionReason.AUDIO_NOT_ALLOWED)

        return VerifiedContent(content=content, content_type=declared)


class _MalformedError(Exception):
    """Estrutura MPEG-4 invalida ou incompleta."""


# Caixa: tipo, inicio do conteudo e fim, em bytes do arquivo.
_Box = tuple[bytes, int, int]


def _boxes(data: bytes, start: int, end: int) -> Iterator[_Box]:
    offset = start
    count = 0
    while offset < end:
        count += 1
        if count > _MAX_BOXES or end - offset < 8:
            raise _MalformedError
        size, kind = struct.unpack(">I4s", data[offset : offset + 8])
        header = 8
        if size == 1:
            if end - offset < 16:
                raise _MalformedError
            size = struct.unpack(">Q", data[offset + 8 : offset + 16])[0]
            header = 16
        elif size == 0:
            size = end - offset
        if size < header or offset + size > end:
            raise _MalformedError
        yield kind, offset + header, offset + size
        offset += size


def _single(boxes: list[_Box], kind: bytes) -> _Box:
    found = [box for box in boxes if box[0] == kind]
    if len(found) != 1:
        raise _MalformedError
    return found[0]


def _child(data: bytes, box: _Box, kind: bytes) -> _Box:
    return _single(list(_boxes(data, box[1], box[2])), kind)


def _accepted_brand(data: bytes, ftyp: _Box) -> bool:
    _, start, end = ftyp
    if end - start < 8:
        return False
    brands = {data[start : start + 4]}
    # Depois da marca principal (4) e da versao (4), as marcas compativeis.
    brands.update(data[pos : pos + 4] for pos in range(start + 8, end - 3, 4))
    return bool(brands & ACCEPTED_BRANDS)


def _duration_seconds(data: bytes, mvhd: _Box) -> float:
    _, start, end = mvhd
    if end - start < 4:
        raise _MalformedError
    version = data[start]
    if version == 1:
        if end - start < 32:
            raise _MalformedError
        timescale, duration = struct.unpack(">IQ", data[start + 20 : start + 32])
    else:
        if end - start < 20:
            raise _MalformedError
        timescale, duration = struct.unpack(">II", data[start + 12 : start + 20])
    if timescale == 0:
        raise _MalformedError
    return duration / timescale


def _is_aac_audio_track(data: bytes, trak: _Box) -> bool:
    mdia = _child(data, trak, b"mdia")
    hdlr = _child(data, mdia, b"hdlr")
    # `hdlr`: versao e flags (4), pre_defined (4) e o tipo do manipulador (4).
    if hdlr[2] - hdlr[1] < 12 or data[hdlr[1] + 8 : hdlr[1] + 12] != b"soun":
        return False
    stbl = _child(data, _child(data, mdia, b"minf"), b"stbl")
    stsd = _child(data, stbl, b"stsd")
    # `stsd`: versao e flags (4) e a quantidade de entradas (4), depois as entradas.
    if stsd[2] - stsd[1] < 8:
        raise _MalformedError
    entries = list(_boxes(data, stsd[1] + 8, stsd[2]))
    return len(entries) == 1 and entries[0][0] == b"mp4a"
