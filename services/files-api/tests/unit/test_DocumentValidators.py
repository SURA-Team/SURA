"""Validacao propria de documento e de audio (ADR-053, item 3; SPEC-001, R5; T048).

Os quatro validadores ficam num arquivo so, com as recusas da tabela de R5.
"""

from __future__ import annotations

import io
import zipfile

import pytest
from document_samples import (
    audio_track,
    corrupted_ooxml,
    encrypted_pdf,
    m4a,
    ooxml,
    pdf,
    pdf_with_action,
    pdf_with_annotation_attachment,
    pdf_with_declared_count,
    pdf_with_launch_action,
    pdf_with_object_streams,
    pdf_with_xfa_form,
    video_track,
)

from files_api.application.ports.content_validator import ContentRejectedError
from files_api.domain.file import FileContentType, RejectionReason
from files_api.infrastructure.documents.document_validator import (
    DocumentContentValidator,
)
from files_api.infrastructure.documents.ooxml_validator import OoxmlValidator
from files_api.infrastructure.documents.pdf_validator import (
    MAX_PAGES,
    MAX_STREAM_DECODED_BYTES,
    PdfValidator,
)
from files_api.infrastructure.documents.text_validator import TextValidator
from files_api.infrastructure.media.mp4_audio_validator import Mp4AudioValidator

MISMATCH = RejectionReason.CONTENT_MISMATCH
DOCUMENT = RejectionReason.DOCUMENT_NOT_ALLOWED
AUDIO = RejectionReason.AUDIO_NOT_ALLOWED


def _rejected(validator, declared: FileContentType, content: bytes) -> RejectionReason:
    with pytest.raises(ContentRejectedError) as error:
        validator.validate(declared, content)
    return error.value.reason


# PDF


def test_PdfSimplesEAceitoSemReescrita() -> None:
    content = pdf(pages=2)

    verified = PdfValidator().validate(FileContentType.PDF, content)

    # ADR-053, item 4: documento nao e reescrito.
    assert verified.content == content
    assert verified.content_type is FileContentType.PDF


@pytest.mark.parametrize(
    "content",
    [pdf(javascript=True), pdf(attachment=True), pdf_with_launch_action(), encrypted_pdf()],
    ids=["javascript", "arquivo-embutido", "launch", "criptografado"],
)
def test_PdfComConteudoAtivoOuCriptografadoERecusado(content: bytes) -> None:
    assert _rejected(PdfValidator(), FileContentType.PDF, content) is DOCUMENT


@pytest.mark.parametrize(
    "content",
    [
        pdf_with_annotation_attachment(),
        pdf_with_annotation_attachment(with_type=False),
        pdf_with_xfa_form(),
        pdf_with_action("/GoToE"),
        pdf_with_action("/ImportData"),
        pdf_with_action("/SubmitForm"),
    ],
    ids=["anexo-por-anotacao", "anexo-sem-type", "xfa", "gotoe", "importdata", "submitform"],
)
def test_PdfComOutroConteudoAtivoERecusado(content: bytes) -> None:
    # ADR-053, item 3, e plano da SPEC-001, M8.
    assert _rejected(PdfValidator(), FileContentType.PDF, content) is DOCUMENT


def test_PdfComAcaoDeNavegacaoEAceito() -> None:
    PdfValidator().validate(FileContentType.PDF, pdf_with_action("/GoTo"))


def test_PdfComFluxosDeObjetosDentroDosLimitesEAceito() -> None:
    content = pdf_with_object_streams(count=2, decoded_bytes=1024 * 1024)

    PdfValidator().validate(FileContentType.PDF, content)


def test_PdfComFluxoAcimaDoLimiteDescompactadoERecusado() -> None:
    # Plano da SPEC-001, M8: um fluxo pequeno que abre em mais de 8 MB.
    content = pdf_with_object_streams(count=1, decoded_bytes=MAX_STREAM_DECODED_BYTES + 1024)

    assert len(content) < 100_000
    assert _rejected(PdfValidator(), FileContentType.PDF, content) is DOCUMENT


def test_PdfComSomaDosFluxosAcimaDoLimiteERecusado() -> None:
    content = pdf_with_object_streams(count=3, decoded_bytes=1024 * 1024)
    validator = PdfValidator(max_total_decoded_bytes=2 * 1024 * 1024)

    assert _rejected(validator, FileContentType.PDF, content) is DOCUMENT


def test_PdfSemPaginasERecusado() -> None:
    assert _rejected(PdfValidator(), FileContentType.PDF, pdf(pages=0)) is DOCUMENT


def test_PdfNoLimiteDePaginasEAceito() -> None:
    # Plano da SPEC-001, M7: ate 5.000 paginas.
    assert MAX_PAGES == 5_000
    PdfValidator().validate(FileContentType.PDF, pdf(pages=MAX_PAGES))


def test_PdfAcimaDoLimiteDePaginasERecusado() -> None:
    assert _rejected(PdfValidator(), FileContentType.PDF, pdf(pages=MAX_PAGES + 1)) is DOCUMENT


def test_PdfQueDeclaraMenosPaginasDoQueTemERecusado() -> None:
    # O `/Count` pode mentir: o percurso conta as paginas de verdade.
    content = pdf_with_declared_count(pages=12, declared=1)

    assert _rejected(PdfValidator(max_pages=10), FileContentType.PDF, content) is DOCUMENT


def test_PdfQueDeclaraMaisPaginasDoQueOLimiteERecusadoSemPercorrer() -> None:
    content = pdf_with_declared_count(pages=1, declared=MAX_PAGES + 1)

    assert _rejected(PdfValidator(), FileContentType.PDF, content) is DOCUMENT


def test_PdfCujaAnaliseVenceOPrazoERecusado() -> None:
    # Plano da SPEC-001, M7: a analise tem ate 5 s; passou, e recusada (fail closed).
    instants = iter([0.0, 6.0])

    def clock() -> float:
        return next(instants, 6.0)

    validator = PdfValidator(deadline_seconds=5.0, clock=clock)

    assert _rejected(validator, FileContentType.PDF, pdf(pages=2)) is DOCUMENT


def test_PdfDentroDoPrazoEAceito() -> None:
    validator = PdfValidator(deadline_seconds=5.0, clock=lambda: 0.0)

    validator.validate(FileContentType.PDF, pdf(pages=2))


def test_ArquivoQueNaoEPdfERecusadoPeloTipo() -> None:
    assert _rejected(PdfValidator(), FileContentType.PDF, b"GIF89a nao e pdf") is MISMATCH


def test_PdfTruncadoERecusado() -> None:
    content = pdf()

    assert _rejected(PdfValidator(), FileContentType.PDF, content[: len(content) // 3]) in {
        DOCUMENT,
        MISMATCH,
    }


# OOXML


@pytest.mark.parametrize(
    ("kind", "declared"),
    [
        ("docx", FileContentType.DOCX),
        ("xlsx", FileContentType.XLSX),
        ("pptx", FileContentType.PPTX),
    ],
)
def test_OoxmlComAPartePrincipalEAceito(kind: str, declared: FileContentType) -> None:
    content = ooxml(kind)

    assert OoxmlValidator().validate(declared, content).content == content


def test_OoxmlDeOutroFormatoQueODeclaradoERecusado() -> None:
    assert _rejected(OoxmlValidator(), FileContentType.DOCX, ooxml("xlsx")) is MISMATCH


def test_OoxmlSemAPartePrincipalERecusado() -> None:
    assert _rejected(OoxmlValidator(), FileContentType.DOCX, ooxml(main_part=False)) is MISMATCH


def test_OoxmlSemContentTypesERecusado() -> None:
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("word/document.xml", b"<documento/>")

    assert _rejected(OoxmlValidator(), FileContentType.DOCX, output.getvalue()) is MISMATCH


@pytest.mark.parametrize(
    "content",
    [
        ooxml(extra={"word/vbaProject.bin": b"macro"}),
        ooxml(macro=True),
    ],
    ids=["vbaProject", "tipo-de-macro"],
)
def test_OoxmlComMacroERecusado(content: bytes) -> None:
    assert _rejected(OoxmlValidator(), FileContentType.DOCX, content) is DOCUMENT


def test_OoxmlAcimaDaRazaoDeCompressaoERecusado() -> None:
    # Bomba de descompactacao: 50 MB de zeros comprimem muito acima de 200 vezes.
    content = ooxml(extra={"word/media/zeros.bin": b"\x00" * 50_000_000})

    assert _rejected(OoxmlValidator(), FileContentType.DOCX, content) is DOCUMENT


def test_OoxmlComEntradasDemaisERecusado() -> None:
    extra = {f"word/p{index}.xml": b"x" for index in range(10_001)}

    assert _rejected(OoxmlValidator(), FileContentType.DOCX, ooxml(extra=extra)) is DOCUMENT


def test_OoxmlComContentTypesInvalidoERecusado() -> None:
    content = ooxml(content_types=b"<Types><nao-fecha>")

    assert _rejected(OoxmlValidator(), FileContentType.DOCX, content) is DOCUMENT


@pytest.mark.parametrize("defect", ["deflate", "metodo-desconhecido"])
def test_OoxmlQueNaoSeLeAteOFimERecusado(defect: str) -> None:
    # Antes, a falha de descompactacao subia sem virar recusa, e o arquivo ficava em
    # quarentena sem o prazo do ADR-023 correr.
    assert _rejected(OoxmlValidator(), FileContentType.DOCX, corrupted_ooxml(defect)) is DOCUMENT


def test_ArquivoQueNaoEZipERecusadoPeloTipo() -> None:
    # O DOCX com senha e um conteiner OLE, nao ZIP: cai aqui.
    ole = bytes.fromhex("d0cf11e0a1b11ae1") + b"\x00" * 512

    assert _rejected(OoxmlValidator(), FileContentType.DOCX, ole) is MISMATCH


# Texto


@pytest.mark.parametrize("declared", [FileContentType.TXT, FileContentType.CSV])
def test_TextoUtf8EAceito(declared: FileContentType) -> None:
    content = "nome;cidade\nJoão;Goiânia\n".encode()

    assert TextValidator().validate(declared, content).content == content


def test_TextoComBomEAceito() -> None:
    TextValidator().validate(FileContentType.TXT, "\ufeffolá".encode())


def test_TextoForaDeUtf8ERecusado() -> None:
    content = "João".encode("latin-1")

    assert _rejected(TextValidator(), FileContentType.TXT, content) is DOCUMENT


def test_TextoComByteNuloERecusado() -> None:
    assert _rejected(TextValidator(), FileContentType.CSV, b"a;b\x00;c") is DOCUMENT


# Despacho por tipo


@pytest.mark.parametrize(
    ("declared", "content"),
    [
        (FileContentType.PDF, pdf()),
        (FileContentType.DOCX, ooxml("docx")),
        (FileContentType.CSV, b"a;b\n"),
    ],
)
def test_ValidadorDeDocumentoDespachaPeloTipo(declared: FileContentType, content: bytes) -> None:
    assert DocumentContentValidator().validate(declared, content).content == content


def test_PdfDeclaradoComoTextoERecusado() -> None:
    # Conteudo diferente do tipo declarado (caso de borda da spec).
    content = ooxml("docx")

    assert _rejected(DocumentContentValidator(), FileContentType.PDF, content) is MISMATCH


# Audio MPEG-4


@pytest.mark.parametrize("brand", [b"M4A ", b"mp42", b"isom"])
def test_AudioAacEmMp4EAceito(brand: bytes) -> None:
    content = m4a(brand=brand)

    verified = Mp4AudioValidator().validate(FileContentType.AUDIO_MP4, content)

    assert verified.content == content


def test_AudioDeExatamente300SegundosEAceito() -> None:
    Mp4AudioValidator().validate(FileContentType.AUDIO_MP4, m4a(seconds=300))


@pytest.mark.parametrize("version", [0, 1])
def test_AudioAcimaDe300SegundosERecusado(version: int) -> None:
    content = m4a(seconds=300.5, version=version)

    assert _rejected(Mp4AudioValidator(), FileContentType.AUDIO_MP4, content) is AUDIO


@pytest.mark.parametrize(
    "tracks",
    [[audio_track(), audio_track()], [video_track()], [audio_track(sample=b"Opus")], []],
    ids=["duas-trilhas", "video", "outro-codec", "sem-trilha"],
)
def test_AudioForaDoFormatoERecusado(tracks: list[bytes]) -> None:
    content = m4a(tracks=tracks)

    assert _rejected(Mp4AudioValidator(), FileContentType.AUDIO_MP4, content) is AUDIO


def test_MarcaNaoAceitaERecusadaPeloTipo() -> None:
    content = m4a(brand=b"qt  ")

    assert _rejected(Mp4AudioValidator(), FileContentType.AUDIO_MP4, content) is MISMATCH


def test_ArquivoQueNaoEMp4ERecusadoPeloTipo() -> None:
    assert _rejected(Mp4AudioValidator(), FileContentType.AUDIO_MP4, b"ID3 mp3") is MISMATCH
