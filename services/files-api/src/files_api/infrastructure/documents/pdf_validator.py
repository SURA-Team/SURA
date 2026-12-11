"""Validacao propria do PDF (ADR-053, item 3; pesquisa da SPEC-001, R5).

Recusa o PDF criptografado, com JavaScript, com acao de abrir programa ou com arquivo
embutido. A estrutura e lida pelo `pypdf`, que resolve tambem os objetos guardados em
fluxos de objetos compactados: procurar os marcadores nos bytes crus nao os enxergaria.
O PDF que o `pypdf` nao consegue abrir e recusado. O conteudo nao e reescrito
(ADR-053, item 4).

A verificacao roda no processo da API, e um PDF montado para demorar a prenderia. Por
isso o documento tem no maximo 5.000 paginas e a analise, no maximo 5 segundos; passou
de um dos dois, e recusado (Tech Lead, 2026-12-11; plano da SPEC-001, M7). As paginas
sao contadas no proprio percurso, e nao pela lista de paginas do `pypdf`, que monta a
arvore inteira antes de responder e e o que mais demora.
"""

from __future__ import annotations

import io
import time
from collections.abc import Callable

from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject, NameObject

from files_api.application.ports.content_validator import (
    ContentRejectedError,
    VerifiedContent,
)
from files_api.domain.file import FileContentType, RejectionReason

PDF_SIGNATURE = b"%PDF-"
# Chaves e acoes que o ADR-053 recusa.
FORBIDDEN_KEYS = frozenset({"/JavaScript", "/JS", "/Launch", "/EmbeddedFiles", "/EmbeddedFile"})
FORBIDDEN_ACTIONS = frozenset({"/JavaScript", "/Launch"})
# Limite de objetos percorridos: protege a verificacao de um PDF montado para demorar.
MAX_VISITED_OBJECTS = 200_000
# Limites da analise (plano da SPEC-001, M7). Um PDF digital de 25 MB tem ate cerca de
# 5.000 paginas; o escaneado, algumas centenas.
MAX_PAGES = 5_000
VALIDATION_DEADLINE_SECONDS = 5.0
# O relogio e consultado a cada tantos objetos, e nao a cada um.
_DEADLINE_CHECK_EVERY = 1_000


class PdfValidator:
    def __init__(
        self,
        *,
        max_pages: int = MAX_PAGES,
        deadline_seconds: float = VALIDATION_DEADLINE_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_pages = max_pages
        self._deadline_seconds = deadline_seconds
        self._clock = clock

    def validate(self, declared: FileContentType, content: bytes) -> VerifiedContent:
        if not content.startswith(PDF_SIGNATURE):
            raise ContentRejectedError(RejectionReason.CONTENT_MISMATCH)

        deadline = _Deadline(self._clock, self._deadline_seconds)
        try:
            reader = PdfReader(io.BytesIO(content), strict=False)
            if reader.is_encrypted:
                raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
            deadline.check()
            # O total declarado e barato de ler e recusa logo o caso comum; o percurso
            # confere o total real, porque o declarado pode mentir.
            declared_pages = _declared_page_count(reader)
            if declared_pages > self._max_pages:
                raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
            pages = _inspect_objects(reader.trailer, self._max_pages, deadline)
            # Sem pagina nenhuma, o documento nao e legivel. Alguns geradores omitem o
            # `/Type /Page`; nesse caso vale o total declarado.
            if pages == 0 and declared_pages == 0:
                raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
        except ContentRejectedError:
            raise
        except Exception as exc:
            # Qualquer falha de leitura e recusa: nada e liberado por omissao.
            raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED) from exc

        return VerifiedContent(content=content, content_type=declared)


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
        if count % _DEADLINE_CHECK_EVERY == 0:
            deadline.check()

        if isinstance(item, DictionaryObject):
            if item.get("/Type") == "/Page":
                pages += 1
                if pages > max_pages:
                    raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
            for name, value in item.items():
                if str(name) in FORBIDDEN_KEYS:
                    raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
                if (
                    str(name) == "/S"
                    and isinstance(value, NameObject)
                    and str(value) in FORBIDDEN_ACTIONS
                ):
                    raise ContentRejectedError(RejectionReason.DOCUMENT_NOT_ALLOWED)
                pending.append(value)
        elif isinstance(item, ArrayObject):
            pending.extend(item)

    deadline.check()
    return pages
