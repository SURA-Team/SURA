"""Validacao propria do PDF (ADR-053, item 3; pesquisa da SPEC-001, R5).

Recusa o PDF criptografado, com JavaScript, com acao de abrir programa ou com arquivo
embutido, inclusive o anexado por anotacao e o formulario XFA, que pode trazer script
(plano da SPEC-001, M8). A estrutura e lida pelo `pypdf`, que resolve tambem os objetos
guardados em fluxos de objetos compactados: procurar os marcadores nos bytes crus nao os
enxergaria. O PDF que o `pypdf` nao consegue abrir e recusado. O conteudo nao e reescrito
(ADR-053, item 4).

A verificacao roda no processo da API, e um PDF montado para demorar ou para ocupar
memoria a prenderia. Por isso (plano da SPEC-001, M7 e M8):

- o documento tem no maximo 5.000 paginas, contadas no proprio percurso, e nao pela
  lista de paginas do `pypdf`, que monta a arvore inteira antes de responder;
- a analise tem no maximo 5 segundos, conferidos a cada objeto e a cada fluxo aberto;
- cada fluxo descompactado tem no maximo 8 MB, e todos juntos, 50 MB.

Passou de qualquer limite, o documento e recusado (fail closed).
"""

from __future__ import annotations

import io
import time
from collections.abc import Callable

from pypdf import PdfReader, apply_configuration
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, NameObject

from files_api.application.ports.content_validator import (
    ContentRejectedError,
    VerifiedContent,
)
from files_api.domain.file import FileContentType, RejectionReason

PDF_SIGNATURE = b"%PDF-"
# Chaves que marcam o conteudo que o ADR-053 recusa: JavaScript, arquivo embutido (no
# documento, `/EmbeddedFiles`, ou numa especificacao de arquivo, `/EF`) e formulario XFA.
FORBIDDEN_KEYS = frozenset(
    {"/JavaScript", "/JS", "/Launch", "/EmbeddedFiles", "/EF", "/XFA", "/RichMediaContent"}
)
# Valores que marcam o mesmo conteudo: `/Type /EmbeddedFile` (o fluxo do arquivo
# embutido) e a anotacao de midia embutida.
FORBIDDEN_TYPES = frozenset({"/EmbeddedFile"})
FORBIDDEN_SUBTYPES = frozenset({"/RichMedia"})
# Acoes recusadas: JavaScript, abrir programa, ir a documento embutido e as acoes de
# formulario que importam ou enviam dados (plano da SPEC-001, M8).
FORBIDDEN_ACTIONS = frozenset({"/JavaScript", "/Launch", "/GoToE", "/ImportData", "/SubmitForm"})
# Limite de objetos percorridos: protege a verificacao de um PDF montado para demorar.
MAX_VISITED_OBJECTS = 200_000
# Limites da analise (plano da SPEC-001, M7). Um PDF digital de 25 MB tem ate cerca de
# 5.000 paginas; o escaneado, algumas centenas.
MAX_PAGES = 5_000
VALIDATION_DEADLINE_SECONDS = 5.0
# Limites da descompactacao (plano da SPEC-001, M8). Os fluxos de objetos de um PDF real
# tem de poucos KB a centenas de KB; o conteudo das paginas e as imagens nao sao abertos.
MAX_STREAM_DECODED_BYTES = 8 * 1024 * 1024
MAX_TOTAL_DECODED_BYTES = 50 * 1024 * 1024

# Limites do `pypdf` valendo so durante a validacao (contexto da chamada, seguro entre
# threads). Cobrem todos os filtros de descompactacao.
_PYPDF_LIMITS = {
    "maximum_declared_stream_length": MAX_STREAM_DECODED_BYTES,
    "array_based_stream_maximum_output_length": MAX_STREAM_DECODED_BYTES,
    "zlib_maximum_output_length": MAX_STREAM_DECODED_BYTES,
    "lzw_maximum_output_length": MAX_STREAM_DECODED_BYTES,
    "run_length_maximum_output_length": MAX_STREAM_DECODED_BYTES,
    "brotli_maximum_output_length": MAX_STREAM_DECODED_BYTES,
    "jbig2_maximum_output_length": MAX_STREAM_DECODED_BYTES,
    "stream_decoding_work_maximum_length": 4 * MAX_STREAM_DECODED_BYTES,
}


class PdfValidator:
    def __init__(
        self,
        *,
        max_pages: int = MAX_PAGES,
        deadline_seconds: float = VALIDATION_DEADLINE_SECONDS,
        max_total_decoded_bytes: int = MAX_TOTAL_DECODED_BYTES,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_pages = max_pages
        self._deadline_seconds = deadline_seconds
        self._max_total_decoded_bytes = max_total_decoded_bytes
        self._clock = clock

    def validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        if not content.startswith(PDF_SIGNATURE):
            raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH)

        deadline = _Deadline(self._clock, self._deadline_seconds)
        try:
            with apply_configuration(**_PYPDF_LIMITS):
                self._inspect(content, deadline)
        except ContentRejectedError:
            raise
        except Exception as exc:
            # Qualquer falha de leitura, inclusive um limite do `pypdf`, e recusa: nada e
            # liberado por omissao.
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED) from exc

        return VerifiedContent(content=content, content_type=declared)

    def _inspect(self, content: bytes, deadline: _Deadline) -> None:
        reader = PdfReader(io.BytesIO(content), strict=False)
        if reader.is_encrypted:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
        deadline.check()

        # O total declarado e barato de ler e recusa logo o caso comum; o percurso
        # confere o total real, porque o declarado pode mentir.
        declared_pages = _declared_page_count(reader)
        if declared_pages > self._max_pages:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)

        _decode_object_streams(reader, self._max_total_decoded_bytes, deadline)
        pages = _inspect_objects(reader.trailer, self._max_pages, deadline)
        # Sem pagina nenhuma, o documento nao e legivel. Alguns geradores omitem o
        # `/Type /Page`; nesse caso vale o total declarado.
        if pages == 0 and declared_pages == 0:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)


class _Deadline:
    """Prazo da analise: passado ele, o documento e recusado (fail closed)."""

    def __init__(self, clock: Callable[[], float], seconds: float) -> None:
        self._clock = clock
        self._expires_at = clock() + seconds

    def check(self) -> None:
        if self._clock() > self._expires_at:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)


def _declared_page_count(reader: PdfReader) -> int:
    """`/Count` da raiz das paginas, ou 0 se ausente; o percurso confere o real."""

    count = reader.trailer["/Root"]["/Pages"].get("/Count")
    return int(count) if isinstance(count, int) else 0


def _decode_object_streams(reader: PdfReader, max_total_bytes: int, deadline: _Deadline) -> None:
    """Abre cada fluxo de objetos uma vez, somando os bytes descompactados.

    O `pypdf` abre o fluxo inteiro ao resolver qualquer objeto dele e guarda o resultado.
    Abrir antes, um por um, deixa conferir o total e o prazo entre um fluxo e outro; o
    percurso depois reaproveita o que ficou guardado.
    """

    total = 0
    for stream_number in sorted({stream for stream, _ in reader.xref_objStm.values()}):
        stream = IndirectObject(stream_number, 0, reader).get_object()
        total += len(stream.get_data())
        if total > max_total_bytes:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
        deadline.check()


def _inspect_objects(root: object, max_pages: int, deadline: _Deadline) -> int:
    """Percorre o grafo de objetos a partir do trailer, sem repetir objeto.

    Recusa o conteudo ativo do ADR-053, o documento acima dos limites de objetos e de
    paginas e a analise que passa do prazo. Devolve o numero de paginas.
    """

    visited: set[tuple[int, int]] = set()
    pending: list[object] = [root]
    count = 0
    pages = 0

    while pending:
        item = pending.pop()
        if isinstance(item, IndirectObject):
            key = (item.idnum, item.generation)
            if key in visited:
                continue
            visited.add(key)
            item = item.get_object()

        count += 1
        if count > MAX_VISITED_OBJECTS:
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
        deadline.check()

        if isinstance(item, DictionaryObject):
            if _is_forbidden(item):
                raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
            if item.get("/Type") == "/Page":
                pages += 1
                if pages > max_pages:
                    raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
            pending.extend(item.values())
        elif isinstance(item, ArrayObject):
            pending.extend(item)

    return pages


def _is_forbidden(item: DictionaryObject) -> bool:
    if any(str(name) in FORBIDDEN_KEYS for name in item):
        return True
    for name, forbidden in (
        ("/Type", FORBIDDEN_TYPES),
        ("/Subtype", FORBIDDEN_SUBTYPES),
        ("/S", FORBIDDEN_ACTIONS),
    ):
        value = item.get(name)
        if isinstance(value, NameObject) and str(value) in forbidden:
            return True
    return False
