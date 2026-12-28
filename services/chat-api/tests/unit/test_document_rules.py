"""Regras do documento (SPEC-029, T032; pesquisa R3; data-model.md)."""

from __future__ import annotations

import pytest

from chat_api.domain.attachment import (
    MAX_DOCUMENT_SIZE_BYTES,
    AttachmentInput,
    AttachmentStatus,
    AttachmentType,
    FileStatus,
    FileSummary,
    InvalidAttachmentsError,
    check_attachment_request,
    document_name,
    validate_attachments,
)
from chat_api.domain.message import (
    BodyProblem,
    InvalidMessageBodyError,
    MessageKind,
    validate_send_input,
)

AUTHOR = "u-autor"
PDF = "application/pdf"


def _summary(**overrides: object) -> FileSummary:
    values: dict[str, object] = {
        "id": "f1",
        "purpose": "chatAttachment",
        "content_type": PDF,
        "size_bytes": 2000,
        "status": FileStatus.QUARANTINED,
        "uploaded_by_id": AUTHOR,
        "name": "Relatorio de vendas.pdf",
    }
    values.update(overrides)
    return FileSummary(**values)  # type: ignore[arg-type]


def _validate(summary: FileSummary) -> list:  # type: ignore[type-arg]
    return validate_attachments(
        AttachmentType.DOCUMENT,
        [AttachmentInput(file_id="f1")],
        {"f1": summary},
        author_user_id=AUTHOR,
    )


def test_documento_aceita_exatamente_um_arquivo() -> None:
    assert (
        check_attachment_request(MessageKind.DOCUMENT, [AttachmentInput("f1")])
        is AttachmentType.DOCUMENT
    )
    with pytest.raises(InvalidAttachmentsError):
        check_attachment_request(
            MessageKind.DOCUMENT, [AttachmentInput("f1"), AttachmentInput("f2")]
        )


def test_documento_nao_tem_legenda() -> None:
    assert validate_send_input("document", None) == (MessageKind.DOCUMENT, None)
    with pytest.raises(InvalidMessageBodyError) as error:
        validate_send_input("document", "olha isso")
    assert error.value.problem is BodyProblem.NOT_ALLOWED


def test_documento_guarda_o_nome_e_comeca_em_verificacao() -> None:
    (item,) = _validate(_summary())

    assert item.name == "Relatorio de vendas.pdf"
    assert item.status is AttachmentStatus.VERIFYING
    assert item.content_type == PDF


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("C:\\Users\\ana\\plano.docx", "plano.docx"),
        ("/tmp/x/planilha.xlsx", "planilha.xlsx"),
        ("  nota.txt  ", "nota.txt"),
        ("pasta/", None),
        (None, None),
        ("a" * 300 + ".pdf", "a" * 255),
    ],
)
def test_nome_do_documento_sem_caminho(raw: str | None, expected: str | None) -> None:
    assert document_name(raw) == expected


@pytest.mark.parametrize(
    "content_type",
    [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "text/plain",
        "text/csv",
    ],
)
def test_tipos_de_documento_aceitos(content_type: str) -> None:
    assert (
        _validate(_summary(content_type=content_type))[0].content_type == content_type
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"content_type": "application/zip"},
        {"content_type": "image/jpeg"},
        {"content_type": "application/x-msdownload"},
        {"size_bytes": MAX_DOCUMENT_SIZE_BYTES + 1},
        {"uploaded_by_id": "outra"},
        {"status": FileStatus.REMOVED},
    ],
)
def test_documento_que_nao_serve_e_recusado(overrides: dict[str, object]) -> None:
    with pytest.raises(InvalidAttachmentsError):
        _validate(_summary(**overrides))


def test_documento_no_teto_e_aceito() -> None:
    assert _validate(_summary(size_bytes=MAX_DOCUMENT_SIZE_BYTES))[0].size_bytes == (
        MAX_DOCUMENT_SIZE_BYTES
    )
