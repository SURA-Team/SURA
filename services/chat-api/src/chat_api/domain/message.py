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


@dataclass(frozen=True, slots=True)
class Message:
    """Mensagem gravada. O perfil do autor e montado na consulta (`ChatProfile`)."""

    id: str
    conversation_id: str
    seq: int
    author_user_id: str
    client_message_id: str
    body: str
    created_at: datetime
