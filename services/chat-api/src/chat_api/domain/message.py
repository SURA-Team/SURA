"""Regras puras da mensagem de texto (modelo de dados da SPEC-024, `messages`).

Sem banco nem HTTP. O texto e gravado como foi escrito, com quebras de linha e emoji, e
contado por ponto de codigo Unicode, a mesma contagem que o aplicativo reproduz com
`Array.from(texto).length` para avisar antes do envio (pesquisa R10).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from chat_api.domain.conversation import (
    ConversationShape,
    ConversationType,
    SendRefusal,
    ViewerContext,
    can_moderate_messages,
)
from chat_api.domain.sticker import InvalidStickerError, validate_sticker_id

BODY_MAX_LENGTH = 4000
PREVIEW_MAX_LENGTH = 200
# Caracteres de controle aceitos: quebra de linha e tabulacao (pesquisa R10).
ALLOWED_CONTROL_CHARACTERS = frozenset("\n\r\t")


class BodyProblem(StrEnum):
    EMPTY = "empty"
    BLANK = "blank"
    TOO_LONG = "tooLong"
    CONTROL_CHARACTER = "controlCharacter"
    # SPEC-030 (T061): `body` num `kind` que nao tem texto (figurinha).
    NOT_ALLOWED = "notAllowed"


class InvalidMessageBodyError(ValueError):
    """Texto recusado (HTTP 400 `VALIDATION_ERROR` no campo `body`)."""

    def __init__(self, problem: BodyProblem) -> None:
        super().__init__(problem.value)
        self.problem = problem


def validate_body(body: str) -> str:
    """Confere o texto e o devolve sem alteracao.

    - de 1 a 4.000 pontos de codigo;
    - nao so espacos em branco (`str.strip()` vazio);
    - sem caractere de controle (categoria Unicode `Cc`) alem de `\\n`, `\\r` e `\\t`. Os
      caracteres de formatacao (`Cf`), como o que une os emoji compostos, sao aceitos.
    """

    if not body:
        raise InvalidMessageBodyError(BodyProblem.EMPTY)
    if len(body) > BODY_MAX_LENGTH:
        raise InvalidMessageBodyError(BodyProblem.TOO_LONG)
    if not body.strip():
        raise InvalidMessageBodyError(BodyProblem.BLANK)
    if any(
        char not in ALLOWED_CONTROL_CHARACTERS and unicodedata.category(char) == "Cc"
        for char in body
    ):
        raise InvalidMessageBodyError(BodyProblem.CONTROL_CHARACTER)
    return body


def preview_body(body: str) -> str:
    """Comeco do texto para `MessagePreview`: ate 200 pontos de codigo."""

    return body[:PREVIEW_MAX_LENGTH]


class MessageKind(StrEnum):
    """Tipo da mensagem (`MessageKind` do contrato, SPEC-031). As specs que trazem outros
    tipos acrescentam valores aqui; o banco nao tem `CHECK` da lista (plano, N12)."""

    TEXT = "text"
    # SPEC-030 (T1): figurinha do pacote fixo (N8) e aviso de tarefa criada (N9).
    STICKER = "sticker"
    TASK_CREATED = "taskCreated"
    # SPEC-029 (R1): uma imagem ou um album de ate 10, um documento e um audio, todos com
    # `attachments`; so `image` tem legenda em `body`.
    IMAGE = "image"
    DOCUMENT = "document"
    AUDIO = "audio"


# Tipos com anexos (SPEC-029, R1).
ATTACHMENT_KINDS: frozenset[MessageKind] = frozenset(
    {MessageKind.IMAGE, MessageKind.DOCUMENT, MessageKind.AUDIO}
)

# Tipos que o aparelho manda em `sendMessage`. `taskCreated` so nasce de
# `publishTaskNotice` (N9); `sticker` leva o `stickerId` da lista fechada (T061); os tipos
# de anexo levam `attachments` (SPEC-029).
SENDABLE_KINDS: frozenset[MessageKind] = frozenset(
    {MessageKind.TEXT, MessageKind.STICKER, *ATTACHMENT_KINDS}
)


class DeletionReason(StrEnum):
    """Quem excluiu: o autor ou a moderacao (`messages.deletion_reason`, SPEC-031)."""

    AUTHOR = "author"
    MODERATION = "moderation"


class MessageState(StrEnum):
    """Situacao derivada das colunas (modelo de dados da SPEC-031, "Situacao da mensagem")."""

    NORMAL = "normal"
    EDITED = "edited"
    DELETED = "deleted"
    REMOVED = "removed"


class InvalidMessageKindError(ValueError):
    """Tipo fora da lista (HTTP 400 `VALIDATION_ERROR` no campo `kind`)."""


@dataclass(frozen=True, slots=True)
class Message:
    """Mensagem gravada. O perfil do autor e montado na consulta (`ChatProfile`).

    `body` e nulo so fora de `kind: text`. Na mensagem excluida, `body` continua no objeto
    (e no banco, ADR-059, item 5); quem monta a resposta usa a lista fechada de campos.
    """

    id: str
    conversation_id: str
    seq: int
    author_user_id: str
    client_message_id: str
    body: str | None
    created_at: datetime
    kind: MessageKind = MessageKind.TEXT
    edited_at: datetime | None = None
    deleted_at: datetime | None = None
    deleted_by_user_id: str | None = None
    deletion_reason: DeletionReason | None = None
    # SPEC-030 (modelo de dados, "Colunas novas em `messages`"). Na mensagem excluida
    # ficam no objeto, como `body`; quem monta a resposta usa a lista fechada de campos.
    mentions: tuple[dict[str, object], ...] | None = None
    reply_to_message_id: str | None = None
    thread_root_id: str | None = None
    sticker_id: str | None = None
    task_id: str | None = None
    task_title: str | None = None
    # SPEC-029: os anexos, na ordem do envio (`domain/attachment.py`, `Attachment`). Na
    # mensagem excluida ficam no objeto, como `body`; a lista fechada os deixa de fora.
    attachments: tuple[Any, ...] = ()

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None

    @property
    def state(self) -> MessageState:
        """Normal, editada, apagada pelo autor ou removida pela moderacao."""

        if self.deleted_at is not None:
            if self.deletion_reason is DeletionReason.MODERATION:
                return MessageState.REMOVED
            return MessageState.DELETED
        if self.edited_at is not None:
            return MessageState.EDITED
        return MessageState.NORMAL


def parse_kind(kind: str | None) -> MessageKind:
    """`kind` ausente vale `text`; fora da lista, `InvalidMessageKindError`."""

    if kind is None:
        return MessageKind.TEXT
    try:
        return MessageKind(kind)
    except ValueError:
        # Sem o valor recebido, que poderia ir a um log (ADR-011).
        raise InvalidMessageKindError("kind") from None


def validate_send_input(
    kind: str | None, body: str | None, sticker_id: str | None = None
) -> tuple[MessageKind, str | None]:
    """Entrada do envio (SPEC-031, T1): tipo padrao `text` e texto obrigatorio em `text`.

    Devolve o tipo e o texto sem alteracao. Sem texto em `text`, o mesmo erro do texto
    vazio (HTTP 400 no campo `body`). SPEC-030 (T061): `kind: sticker` exige `stickerId`
    da lista fechada e nenhum `body`; `stickerId` fora de `kind: sticker` e recusado.
    """

    parsed = parse_kind(kind)
    if parsed not in SENDABLE_KINDS:
        # SPEC-030: o aviso de tarefa nao e enviado pelo aparelho (N9).
        raise InvalidMessageKindError("kind")
    if parsed is MessageKind.STICKER:
        validate_sticker_id(sticker_id)
        if body is not None:
            raise InvalidMessageBodyError(BodyProblem.NOT_ALLOWED)
        return parsed, None
    if sticker_id is not None:
        raise InvalidStickerError("stickerId")
    if parsed in ATTACHMENT_KINDS:
        # SPEC-029 (R3, A6): legenda opcional so em `image`; `document` e `audio` sem texto.
        # Os anexos sao conferidos em `domain/attachment.py`.
        if body is None:
            return parsed, None
        if parsed is not MessageKind.IMAGE:
            raise InvalidMessageBodyError(BodyProblem.NOT_ALLOWED)
        validate_body(body)
        return parsed, body
    if body is None:
        raise InvalidMessageBodyError(BodyProblem.EMPTY)
    validate_body(body)
    return parsed, body


# --- Regras da edicao (SPEC-031, T032; pesquisa R3 e R4) -----------------------------
#
# Puras: o instante do pedido (`now`) vem do relogio do banco, lido pelo caso de uso na
# primeira instrucao da transacao (R3), e a recusa de quem escreve (`publish_refusal`) e a
# mesma de `sendMessage` (`domain/conversation.py`, `send_refusal`), calculada pelo caso
# de uso. A exclusao (T055) usa o mesmo prazo, `within_change_window`.

# Tipos cujo `body` o autor edita. Os outros `kind` entram aqui so se a spec dona deles
# disser que a legenda e editavel (plano, T17; contrato, `editMessage`, "Tipo da mensagem").
# SPEC-029 (A6): a legenda da imagem nao e editavel no MVP; `image`, `document` e `audio`
# ficam fora e recebem `KIND_NOT_EDITABLE`.
EDITABLE_KINDS: frozenset[MessageKind] = frozenset({MessageKind.TEXT})


class EditRefusal(StrEnum):
    """Por que a edicao e recusada, na ordem em que e conferida (ADR-019: 404, 403, 409)."""

    # Mensagem ja apagada ou removida: HTTP 404 `MESSAGE_NOT_FOUND` (D-031-1).
    MESSAGE_NOT_FOUND = "messageNotFound"
    # Canal geral sem `chat.generalChannel.publish`: HTTP 403 `FORBIDDEN`.
    MISSING_PERMISSION = "missingPermission"
    # Colega de perfil restrito, sem `chat.restrictedProfiles.contact` e sem autorizacao de
    # continuacao: HTTP 403 `FORBIDDEN`, como no envio (SPEC-023, R7).
    RESTRICTED_COUNTERPART = "restrictedCounterpart"
    # Mensagem de outra pessoa: HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED` (cenario 1.4).
    NOT_AUTHOR = "notAuthor"
    # Sem poder escrever na conversa (`viewer.canPublish` falso): HTTP 409
    # `CONVERSATION_ACTION_NOT_ALLOWED`.
    NOT_ALLOWED = "notAllowed"
    # `kind` sem texto a editar (figurinha, aviso de tarefa): HTTP 409 `KIND_NOT_EDITABLE`
    # (SPEC-030, T062).
    KIND_NOT_EDITABLE = "kindNotEditable"
    # Pedido recebido depois de `created_at` mais a janela: HTTP 409
    # `MESSAGE_WINDOW_EXPIRED` (cenario 1.3).
    WINDOW_EXPIRED = "windowExpired"


def change_deadline(message: Message, edit_window_seconds: int) -> datetime:
    """Ate quando o autor edita e exclui: o envio mais a janela, contado sempre do envio,
    e nao da edicao anterior (R3; caso de borda das varias edicoes)."""

    return message.created_at + timedelta(seconds=edit_window_seconds)


def within_change_window(
    message: Message, now: datetime, edit_window_seconds: int
) -> bool:
    """O instante igual ao limite ainda vale; um microssegundo depois, nao."""

    return now <= change_deadline(message, edit_window_seconds)


def edit_refusal(
    message: Message,
    *,
    editor_user_id: str,
    now: datetime,
    edit_window_seconds: int,
    publish_refusal: SendRefusal | None,
    editable_kinds: frozenset[MessageKind] = EDITABLE_KINDS,
) -> EditRefusal | None:
    """Recusa da edicao, ou `None` quando o autor pode trocar o texto (R4).

    `publish_refusal` e o resultado de `send_refusal` para quem edita (`None` quando pode
    escrever). A mensagem ja chega do periodo vigente
    de quem edita; a de antes da entrada e o 404 do caso de uso.
    """

    if message.is_deleted:
        return EditRefusal.MESSAGE_NOT_FOUND
    if publish_refusal is SendRefusal.MISSING_PERMISSION:
        return EditRefusal.MISSING_PERMISSION
    if publish_refusal is SendRefusal.RESTRICTED_COUNTERPART:
        return EditRefusal.RESTRICTED_COUNTERPART
    if message.author_user_id != editor_user_id:
        return EditRefusal.NOT_AUTHOR
    if publish_refusal is not None:
        return EditRefusal.NOT_ALLOWED
    if message.kind not in editable_kinds:
        return EditRefusal.KIND_NOT_EDITABLE
    if not within_change_window(message, now, edit_window_seconds):
        return EditRefusal.WINDOW_EXPIRED
    return None


# --- Regras da exclusao pelo autor (SPEC-031, T055; pesquisa R4; plano, N3 e N4) -------
#
# Puras, com o mesmo prazo da edicao (`within_change_window`). A mensagem ja excluida nao
# passa por aqui: o caso de uso responde a repeticao com o aviso como esta (D-031-1). A
# exclusao do autor nao exige `canPublish` (N3), e a propria mensagem segue sempre esta
# regra, com prazo, mesmo para o dono da conversa ou quem tem `chat.messages.moderate`
# (N4). A remocao da mensagem de outra pessoa e a moderacao (`moderation_delete_refusal`,
# T069; ADR-063).


class DeleteRefusal(StrEnum):
    """Por que a exclusao e recusada, na ordem em que e conferida."""

    # Mensagem de outra pessoa pela regra do autor: o caso de uso passa a moderacao.
    NOT_AUTHOR = "notAuthor"
    # Pedido recebido depois de `created_at` mais a janela: HTTP 409
    # `MESSAGE_WINDOW_EXPIRED` (cenario 2.2).
    WINDOW_EXPIRED = "windowExpired"
    # Moderacao em grupo ou canal sem ser o dono e sem `chat.messages.moderate`: HTTP 403
    # `FORBIDDEN` com `requiredPermission` (cenario 3.3; ADR-063, item 6).
    MISSING_PERMISSION = "missingPermission"
    # Moderacao na conversa 1 pra 1: HTTP 409 `CONVERSATION_ACTION_NOT_ALLOWED` (cenario
    # 3.4; ADR-063, item 2).
    NOT_ALLOWED = "notAllowed"


def author_delete_refusal(
    message: Message,
    *,
    deleter_user_id: str,
    now: datetime,
    edit_window_seconds: int,
) -> DeleteRefusal | None:
    """Recusa da exclusao pelo autor, ou `None` quando ele pode excluir (R4).

    A mensagem chega nao excluida e do periodo vigente de quem exclui.
    """

    if message.author_user_id != deleter_user_id:
        return DeleteRefusal.NOT_AUTHOR
    if not within_change_window(message, now, edit_window_seconds):
        return DeleteRefusal.WINDOW_EXPIRED
    return None


# --- Remocao pela moderacao (SPEC-031, T069; pesquisa R4; ADR-063, itens 2, 3 e 6) ------


def moderation_delete_refusal(
    shape: ConversationShape, context: ViewerContext
) -> DeleteRefusal | None:
    """Recusa da remocao da mensagem de outra pessoa, ou `None` quando e aceita.

    A mesma regra de `viewer.canModerateMessages` (`can_moderate_messages`), a qualquer
    tempo (cenario 3.6): nao recebe o instante nem a mensagem. A propria mensagem nunca
    passa por aqui, nem a de quem modera (N4; ADR-063, item 3).
    """

    if shape.type is ConversationType.DIRECT:
        return DeleteRefusal.NOT_ALLOWED
    if not can_moderate_messages(shape, context):
        return DeleteRefusal.MISSING_PERMISSION
    return None
