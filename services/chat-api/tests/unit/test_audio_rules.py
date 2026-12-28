"""Regras do audio (SPEC-029, T040; pesquisa R3; data-model.md)."""

from __future__ import annotations

import pytest

from chat_api.domain.attachment import (
    MAX_AUDIO_SIZE_BYTES,
    AttachmentInput,
    AttachmentType,
    FileStatus,
    FileSummary,
    InvalidAttachmentsError,
    check_attachment_request,
    validate_attachments,
)
from chat_api.domain.message import (
    InvalidMessageBodyError,
    MessageKind,
    validate_send_input,
)

AUTHOR = "u-autor"


def _summary(**overrides: object) -> FileSummary:
    values: dict[str, object] = {
        "id": "f1",
        "purpose": "chatAttachment",
        "content_type": "audio/mp4",
        "size_bytes": 5000,
        "status": FileStatus.QUARANTINED,
        "uploaded_by_id": AUTHOR,
        "name": "gravacao.m4a",
    }
    values.update(overrides)
    return FileSummary(**values)  # type: ignore[arg-type]


@pytest.mark.parametrize("seconds", [1, 42, 300])
def test_audio_com_duracao_de_1_a_300_segundos(seconds: int) -> None:
    inputs = [AttachmentInput("f1", duration_seconds=seconds)]
    assert check_attachment_request(MessageKind.AUDIO, inputs) is AttachmentType.AUDIO

    (item,) = validate_attachments(
        AttachmentType.AUDIO, inputs, {"f1": _summary()}, author_user_id=AUTHOR
    )
    assert item.duration_seconds == seconds
    # O nome do arquivo so fica no documento.
    assert item.name is None


@pytest.mark.parametrize("seconds", [None, 0, 301])
def test_audio_sem_duracao_ou_fora_do_limite_e_recusado(seconds: int | None) -> None:
    with pytest.raises(InvalidAttachmentsError):
        check_attachment_request(
            MessageKind.AUDIO, [AttachmentInput("f1", duration_seconds=seconds)]
        )


def test_audio_aceita_exatamente_um_arquivo() -> None:
    with pytest.raises(InvalidAttachmentsError):
        check_attachment_request(
            MessageKind.AUDIO,
            [
                AttachmentInput("f1", duration_seconds=3),
                AttachmentInput("f2", duration_seconds=3),
            ],
        )


def test_audio_nao_tem_legenda() -> None:
    with pytest.raises(InvalidMessageBodyError):
        validate_send_input("audio", "ouve")


@pytest.mark.parametrize(
    "overrides",
    [
        {"content_type": "audio/mpeg"},
        {"content_type": "video/mp4"},
        {"size_bytes": MAX_AUDIO_SIZE_BYTES + 1},
    ],
)
def test_audio_que_nao_serve_e_recusado(overrides: dict[str, object]) -> None:
    with pytest.raises(InvalidAttachmentsError):
        validate_attachments(
            AttachmentType.AUDIO,
            [AttachmentInput("f1", duration_seconds=5)],
            {"f1": _summary(**overrides)},
            author_user_id=AUTHOR,
        )
