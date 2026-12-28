"""Regras dos anexos de imagem (SPEC-029, T015; pesquisa R3 e R4; data-model.md)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.attachment import (
    MAX_IMAGE_SIZE_BYTES,
    Attachment,
    AttachmentInput,
    AttachmentStatus,
    AttachmentType,
    FileStatus,
    FileSummary,
    InvalidAttachmentsError,
    ReadUrlOutcome,
    check_attachment_request,
    next_status,
    validate_attachments,
    visible_attachments,
)
from chat_api.domain.message import (
    InvalidMessageBodyError,
    MessageKind,
    validate_send_input,
)

AUTHOR = "u-autor"


def _summary(file_id: str, **overrides: object) -> FileSummary:
    values: dict[str, object] = {
        "id": file_id,
        "purpose": "chatAttachment",
        "content_type": "image/jpeg",
        "size_bytes": 1000,
        "status": FileStatus.RELEASED,
        "uploaded_by_id": AUTHOR,
        "name": "foto.jpg",
    }
    values.update(overrides)
    return FileSummary(**values)  # type: ignore[arg-type]


def _inputs(*file_ids: str) -> list[AttachmentInput]:
    return [AttachmentInput(file_id=file_id) for file_id in file_ids]


def test_imagem_aceita_de_1_a_10_arquivos() -> None:
    assert (
        check_attachment_request(MessageKind.IMAGE, _inputs("f1"))
        is AttachmentType.IMAGE
    )
    ten = _inputs(*(f"f{i}" for i in range(10)))
    assert check_attachment_request(MessageKind.IMAGE, ten) is AttachmentType.IMAGE


@pytest.mark.parametrize("count", [0, 11])
def test_imagem_sem_arquivo_ou_com_mais_de_10_e_recusada(count: int) -> None:
    with pytest.raises(InvalidAttachmentsError):
        check_attachment_request(
            MessageKind.IMAGE, _inputs(*(f"f{i}" for i in range(count)))
        )


def test_o_mesmo_arquivo_duas_vezes_e_recusado() -> None:
    with pytest.raises(InvalidAttachmentsError):
        check_attachment_request(MessageKind.IMAGE, _inputs("f1", "f1"))


def test_duracao_na_imagem_e_recusada() -> None:
    with pytest.raises(InvalidAttachmentsError):
        check_attachment_request(
            MessageKind.IMAGE, [AttachmentInput(file_id="f1", duration_seconds=3)]
        )


@pytest.mark.parametrize("kind", [MessageKind.TEXT, MessageKind.STICKER])
def test_anexo_fora_dos_tipos_de_anexo_e_recusado(kind: MessageKind) -> None:
    with pytest.raises(InvalidAttachmentsError):
        check_attachment_request(kind, _inputs("f1"))
    assert check_attachment_request(kind, ()) is None


def test_legenda_da_imagem_e_opcional() -> None:
    assert validate_send_input("image", None) == (MessageKind.IMAGE, None)
    assert validate_send_input("image", "legenda") == (MessageKind.IMAGE, "legenda")


def test_legenda_vazia_na_imagem_e_recusada() -> None:
    with pytest.raises(InvalidMessageBodyError):
        validate_send_input("image", "   ")


def test_arquivo_liberado_vira_disponivel_e_em_quarentena_vira_verificando() -> None:
    accepted = validate_attachments(
        AttachmentType.IMAGE,
        _inputs("f1", "f2"),
        {
            "f1": _summary("f1"),
            "f2": _summary(
                "f2", status=FileStatus.QUARANTINED, content_type="image/heic"
            ),
        },
        author_user_id=AUTHOR,
    )

    assert [item.status for item in accepted] == [
        AttachmentStatus.AVAILABLE,
        AttachmentStatus.VERIFYING,
    ]
    assert [item.position for item in accepted] == [0, 1]
    # O nome do arquivo so fica no documento.
    assert all(item.name is None for item in accepted)


@pytest.mark.parametrize(
    "overrides",
    [
        {"purpose": "userAvatar"},
        {"uploaded_by_id": "outra-pessoa"},
        {"status": FileStatus.REMOVED},
        {"content_type": "application/pdf"},
        {"content_type": "image/gif"},
        {"size_bytes": MAX_IMAGE_SIZE_BYTES + 1},
    ],
)
def test_arquivo_que_nao_serve_para_a_imagem_e_recusado(
    overrides: dict[str, object],
) -> None:
    with pytest.raises(InvalidAttachmentsError):
        validate_attachments(
            AttachmentType.IMAGE,
            _inputs("f1"),
            {"f1": _summary("f1", **overrides)},
            author_user_id=AUTHOR,
        )


def test_arquivo_inexistente_e_recusado() -> None:
    with pytest.raises(InvalidAttachmentsError):
        validate_attachments(
            AttachmentType.IMAGE, _inputs("f1"), {"f1": None}, author_user_id=AUTHOR
        )


def test_imagem_no_teto_e_aceita() -> None:
    accepted = validate_attachments(
        AttachmentType.IMAGE,
        _inputs("f1"),
        {"f1": _summary("f1", size_bytes=MAX_IMAGE_SIZE_BYTES)},
        author_user_id=AUTHOR,
    )
    assert accepted[0].size_bytes == MAX_IMAGE_SIZE_BYTES


def _attachment(status: AttachmentStatus) -> Attachment:
    return Attachment(
        id=f"a-{status.value}",
        file_id="f",
        position=0,
        type=AttachmentType.IMAGE,
        content_type="image/jpeg",
        size_bytes=1,
        status=status,
        name=None,
        duration_seconds=None,
        status_changed_at=None,
    )


def test_reprovado_so_aparece_para_o_autor() -> None:
    items = [_attachment(status) for status in AttachmentStatus]

    assert len(visible_attachments(items, for_author=True)) == 3
    assert [item.status for item in visible_attachments(items, for_author=False)] == [
        AttachmentStatus.VERIFYING,
        AttachmentStatus.AVAILABLE,
    ]


NOW = datetime(2026, 12, 19, 12, tzinfo=UTC)


@pytest.mark.parametrize(
    ("outcome", "age", "expected"),
    [
        (ReadUrlOutcome.RELEASED, timedelta(0), AttachmentStatus.AVAILABLE),
        (ReadUrlOutcome.NOT_FOUND, timedelta(0), AttachmentStatus.REJECTED),
        (ReadUrlOutcome.QUARANTINED, timedelta(minutes=29), AttachmentStatus.VERIFYING),
        (ReadUrlOutcome.QUARANTINED, timedelta(minutes=30), AttachmentStatus.REJECTED),
    ],
)
def test_estado_depois_da_consulta(
    outcome: ReadUrlOutcome, age: timedelta, expected: AttachmentStatus
) -> None:
    assert next_status(outcome, status_changed_at=NOW - age, now=NOW) is expected
