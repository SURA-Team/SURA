"""Regras puras dos anexos das mensagens (SPEC-029; pesquisa R1, R3 e R4; data-model.md).

Sem banco nem HTTP. O Chat nao confia no tipo nem no tamanho declarados pelo aplicativo:
confere o resumo do Servico de Arquivos (`getFileSummary`, A3). O que contraria as regras
responde HTTP 400 `VALIDATION_ERROR` com `details.field: attachments`, sem dizer qual caso,
para nao revelar arquivo de outra pessoa (R3).

| `kind`     | Anexos  | Tipo do conteudo                                 | Legenda  | Duracao       |
| ---------- | ------- | ------------------------------------------------ | -------- | ------------- |
| `image`    | 1 a 10  | JPEG, PNG, HEIC, WebP                            | opcional | proibida      |
| `document` | 1       | PDF, DOCX, XLSX, PPTX, TXT, CSV                  | proibida | proibida      |
| `audio`    | 1       | AAC em MPEG-4 (`audio/mp4`, o gravador; ADR-053) | proibida | 1 a 300 s     |

A legenda e o `body` da mensagem e e conferida em `domain/message.py`
(`validate_send_input`).
"""

from __future__ import annotations

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from chat_api.domain.message import MessageKind

# Finalidade do arquivo do anexo no Servico de Arquivos (ADR-054, item 4).
CHAT_ATTACHMENT_PURPOSE = "chatAttachment"
# Tetos do contrato de Arquivos ("Finalidades, tipos e tamanhos"): ADR-015 e ADR-053.
MAX_IMAGE_SIZE_BYTES = 10_485_760
MAX_DOCUMENT_SIZE_BYTES = 26_214_400
MAX_AUDIO_SIZE_BYTES = 26_214_400
MAX_IMAGES = 10
MIN_AUDIO_SECONDS = 1
MAX_AUDIO_SECONDS = 300
NAME_MAX_LENGTH = 255
# Sem resposta da verificacao neste prazo, o anexo e reprovado (A4): o dobro da janela de
# 15 minutos do ADR-023.
DEFAULT_VERIFY_TIMEOUT = timedelta(minutes=30)

IMAGE_CONTENT_TYPES = frozenset({"image/jpeg", "image/png", "image/heic", "image/webp"})
DOCUMENT_CONTENT_TYPES = frozenset(
    {
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "text/plain",
        "text/csv",
    }
)
AUDIO_CONTENT_TYPES = frozenset({"audio/mp4"})


class AttachmentType(StrEnum):
    IMAGE = "image"
    DOCUMENT = "document"
    AUDIO = "audio"


class AttachmentStatus(StrEnum):
    """Estado do anexo (data-model.md, "Estados do anexo"). `available` e `rejected` sao
    finais."""

    VERIFYING = "verifying"
    AVAILABLE = "available"
    REJECTED = "rejected"


class FileStatus(StrEnum):
    """`FileStatus` do contrato de Arquivos (ADR-023)."""

    QUARANTINED = "quarantined"
    RELEASED = "released"
    REMOVED = "removed"


_TYPE_OF_KIND: dict[MessageKind, AttachmentType] = {
    MessageKind.IMAGE: AttachmentType.IMAGE,
    MessageKind.DOCUMENT: AttachmentType.DOCUMENT,
    MessageKind.AUDIO: AttachmentType.AUDIO,
}
_CONTENT_TYPES: dict[AttachmentType, frozenset[str]] = {
    AttachmentType.IMAGE: IMAGE_CONTENT_TYPES,
    AttachmentType.DOCUMENT: DOCUMENT_CONTENT_TYPES,
    AttachmentType.AUDIO: AUDIO_CONTENT_TYPES,
}
_MAX_SIZE: dict[AttachmentType, int] = {
    AttachmentType.IMAGE: MAX_IMAGE_SIZE_BYTES,
    AttachmentType.DOCUMENT: MAX_DOCUMENT_SIZE_BYTES,
    AttachmentType.AUDIO: MAX_AUDIO_SIZE_BYTES,
}


class InvalidAttachmentsError(ValueError):
    """Anexos recusados (HTTP 400 `VALIDATION_ERROR` em `attachments`), sem o motivo."""

    def __init__(self) -> None:
        super().__init__("attachments")


@dataclass(frozen=True, slots=True)
class AttachmentInput:
    """`SendMessageAttachmentInput`: o arquivo ja enviado e, no audio, a duracao."""

    file_id: str
    duration_seconds: int | None = None


@dataclass(frozen=True, slots=True)
class FileSummary:
    """Resumo de `getFileSummary` (contrato de Arquivos), sem conteudo nem URL."""

    id: str
    purpose: str
    content_type: str
    size_bytes: int
    status: FileStatus
    uploaded_by_id: str
    name: str | None = None


@dataclass(frozen=True, slots=True)
class Attachment:
    """Anexo gravado (`message_attachments`). `file_id` nunca vai na resposta."""

    id: str
    file_id: str
    position: int
    type: AttachmentType
    content_type: str
    size_bytes: int
    status: AttachmentStatus
    name: str | None = None
    duration_seconds: int | None = None
    status_changed_at: datetime | None = None


def attachment_type_of(kind: MessageKind) -> AttachmentType | None:
    """O tipo de anexo do `kind`, ou `None` nos tipos sem anexo."""

    return _TYPE_OF_KIND.get(kind)


def check_attachment_request(
    kind: MessageKind, inputs: Sequence[AttachmentInput]
) -> AttachmentType | None:
    """Confere a forma do pedido, antes de qualquer chamada ao Servico de Arquivos.

    - `attachments` obrigatorio nos tipos de anexo e proibido nos demais;
    - `image` de 1 a 10; `document` e `audio`, exatamente 1;
    - o mesmo arquivo duas vezes na mensagem e recusado;
    - `durationSeconds` obrigatoria no audio, de 1 a 300, e proibida nos demais.

    Devolve o tipo dos anexos, ou `None` quando a mensagem nao tem anexo.
    """

    attachment_type = attachment_type_of(kind)
    if attachment_type is None:
        if inputs:
            raise InvalidAttachmentsError
        return None
    if not inputs:
        raise InvalidAttachmentsError
    limit = MAX_IMAGES if attachment_type is AttachmentType.IMAGE else 1
    if len(inputs) > limit:
        raise InvalidAttachmentsError
    file_ids = [item.file_id for item in inputs]
    if len(set(file_ids)) != len(file_ids) or any(not file_id for file_id in file_ids):
        raise InvalidAttachmentsError
    for item in inputs:
        if attachment_type is AttachmentType.AUDIO:
            if item.duration_seconds is None or not (
                MIN_AUDIO_SECONDS <= item.duration_seconds <= MAX_AUDIO_SECONDS
            ):
                raise InvalidAttachmentsError
        elif item.duration_seconds is not None:
            raise InvalidAttachmentsError
    return attachment_type


@dataclass(frozen=True, slots=True)
class NewAttachment:
    """Anexo conferido, pronto para gravar com a mensagem."""

    id: str
    file_id: str
    position: int
    type: AttachmentType
    content_type: str
    size_bytes: int
    status: AttachmentStatus
    name: str | None
    duration_seconds: int | None


def validate_attachments(
    attachment_type: AttachmentType,
    inputs: Sequence[AttachmentInput],
    summaries: Mapping[str, FileSummary | None],
    *,
    author_user_id: str,
) -> list[NewAttachment]:
    """Confere cada arquivo pelo resumo do Servico de Arquivos (R3) e monta os anexos.

    Recusa (sem dizer qual caso): arquivo inexistente, de outra finalidade, de outra
    pessoa, ja removido, de tipo que nao confere com o `kind` ou acima do teto. O estado
    inicial vem da situacao do arquivo: `quarantined` vira `verifying`, `released` vira
    `available` (R4).
    """

    accepted: list[NewAttachment] = []
    for position, item in enumerate(inputs):
        summary = summaries.get(item.file_id)
        if (
            summary is None
            or summary.purpose != CHAT_ATTACHMENT_PURPOSE
            or summary.uploaded_by_id != author_user_id
            or summary.status is FileStatus.REMOVED
            or summary.content_type not in _CONTENT_TYPES[attachment_type]
            or not (1 <= summary.size_bytes <= _MAX_SIZE[attachment_type])
        ):
            raise InvalidAttachmentsError
        accepted.append(
            NewAttachment(
                id=str(uuid.uuid4()),
                file_id=item.file_id,
                position=position,
                type=attachment_type,
                content_type=summary.content_type,
                size_bytes=summary.size_bytes,
                status=initial_status(summary.status),
                name=(
                    document_name(summary.name)
                    if attachment_type is AttachmentType.DOCUMENT
                    else None
                ),
                duration_seconds=(
                    item.duration_seconds
                    if attachment_type is AttachmentType.AUDIO
                    else None
                ),
            )
        )
    return accepted


def initial_status(file_status: FileStatus) -> AttachmentStatus:
    if file_status is FileStatus.RELEASED:
        return AttachmentStatus.AVAILABLE
    if file_status is FileStatus.QUARANTINED:
        return AttachmentStatus.VERIFYING
    raise InvalidAttachmentsError


def document_name(name: str | None) -> str | None:
    """O nome do documento sem caminho (data-model.md, `message_attachments.name`): so o
    que vem depois da ultima barra, sem espacos nas pontas e ate 255 caracteres."""

    if name is None:
        return None
    base = name.replace("\\", "/").rsplit("/", 1)[-1].strip()
    return base[:NAME_MAX_LENGTH] or None


def visible_attachments(
    attachments: Sequence[Attachment], *, for_author: bool
) -> tuple[Attachment, ...]:
    """O que quem le recebe: `verifying` e `available` para todos; `rejected` so para o
    autor (R4; cenarios 1.5 e 1.10)."""

    return tuple(
        item
        for item in attachments
        if for_author or item.status is not AttachmentStatus.REJECTED
    )


class ReadUrlOutcome(StrEnum):
    """Resposta de `issueFileReadUrl` (contrato de Arquivos): 200, 409 ou 404."""

    RELEASED = "released"
    QUARANTINED = "quarantined"
    NOT_FOUND = "notFound"


def next_status(
    outcome: ReadUrlOutcome,
    *,
    status_changed_at: datetime,
    now: datetime,
    timeout: timedelta = DEFAULT_VERIFY_TIMEOUT,
) -> AttachmentStatus:
    """Estado do anexo `verifying` depois da consulta (A4; data-model.md).

    200 e `available`, 404 e `rejected`, 409 continua `verifying`, salvo se passou do
    prazo sem resposta da verificacao: entao `rejected`.
    """

    if outcome is ReadUrlOutcome.RELEASED:
        return AttachmentStatus.AVAILABLE
    if outcome is ReadUrlOutcome.NOT_FOUND:
        return AttachmentStatus.REJECTED
    if now - status_changed_at >= timeout:
        return AttachmentStatus.REJECTED
    return AttachmentStatus.VERIFYING
