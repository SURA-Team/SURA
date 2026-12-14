"""Regras puras da mensagem de texto (modelo de dados da SPEC-024, `messages`).

Sem banco nem HTTP. O texto e gravado como foi escrito, com quebras de linha e emoji, e
contado por ponto de codigo Unicode, a mesma contagem que o aplicativo reproduz com
`Array.from(texto).length` para avisar antes do envio (pesquisa R10).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

BODY_MAX_LENGTH = 4000
PREVIEW_MAX_LENGTH = 200
# Caracteres de controle aceitos: quebra de linha e tabulacao (pesquisa R10).
ALLOWED_CONTROL_CHARACTERS = frozenset("\n\r\t")


class BodyProblem(StrEnum):
    EMPTY = "empty"
    BLANK = "blank"
    TOO_LONG = "tooLong"
    CONTROL_CHARACTER = "controlCharacter"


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


def validate_send_input(kind: str | None, body: str | None) -> tuple[MessageKind, str | None]:
    """Entrada do envio (SPEC-031, T1): tipo padrao `text` e texto obrigatorio em `text`.

    Devolve o tipo e o texto sem alteracao. Sem texto em `text`, o mesmo erro do texto
    vazio (HTTP 400 no campo `body`).
    """

    parsed = parse_kind(kind)
    if parsed is MessageKind.TEXT:
        if body is None:
            raise InvalidMessageBodyError(BodyProblem.EMPTY)
        validate_body(body)
    return parsed, body
