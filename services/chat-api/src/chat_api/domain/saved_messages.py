"""Regras puras das mensagens fixadas, favoritas e categorias (SPEC-034).

Sem banco nem HTTP (modelo de dados da SPEC-034, "Dominio — regras puras"):

- `PinDuration` e `pin_expires_at`: o prazo da fixada (DEC-018 q3). O caso de uso usa a
  hora do banco; a regra so soma o intervalo. `always` nao vence;
- `MAX_PINNED_MESSAGES`: ate 3 fixadas vigentes por conversa (pesquisa R3);
- `normalize_category_name` e `category_name_key`: o nome da categoria e a chave do nome
  repetido (pesquisa R10). O nome e gravado como foi escrito, sem os espacos do comeco e
  do fim; a chave aplica NFKC, reduz os espacos internos a um e usa `casefold()`. Acentos
  contam: um nome com acento e o mesmo nome sem acento sao diferentes;
- `MAX_CATEGORIES_PER_USER`: ate 20 categorias por pessoa.

- `can_pin_messages` e `pin_refusal`: quem fixa e desafixa e a recusa de quem nao pode
  (DEC-008 q2, T21, ADR-063 e pesquisa R2). `build_viewer`, em `domain/conversation.py`,
  chama `can_pin_messages` para o `viewer.canPinMessages`.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum

from chat_api.domain.conversation import (
    ConversationShape,
    ConversationType,
    ParticipantRole,
    ViewerContext,
    is_read_only,
)

MAX_PINNED_MESSAGES = 3
MAX_CATEGORIES_PER_USER = 20
MAX_CATEGORY_NAME_LENGTH = 40


class PinDuration(StrEnum):
    """Por quanto tempo a mensagem fica fixada (`PinDuration` do contrato)."""

    ONE_DAY = "oneDay"
    SEVEN_DAYS = "sevenDays"
    ALWAYS = "always"


PIN_DURATION_INTERVALS: dict[PinDuration, timedelta | None] = {
    PinDuration.ONE_DAY: timedelta(hours=24),
    PinDuration.SEVEN_DAYS: timedelta(days=7),
    PinDuration.ALWAYS: None,
}


def pin_expires_at(duration: PinDuration, pinned_at: datetime) -> datetime | None:
    """Quando a fixacao vence: `pinned_at` + 24 horas ou + 7 dias; nada em `always`."""

    interval = PIN_DURATION_INTERVALS[duration]
    return None if interval is None else pinned_at + interval


class CategoryNameProblem(StrEnum):
    BLANK = "blank"
    TOO_LONG = "tooLong"
    CONTROL_CHARACTER = "controlCharacter"


class InvalidCategoryNameError(ValueError):
    """Nome recusado (HTTP 400 `VALIDATION_ERROR` no campo `name`)."""

    def __init__(self, problem: CategoryNameProblem) -> None:
        super().__init__(problem.value)
        self.problem = problem


def _is_space(char: str) -> bool:
    """Espaço que sai das pontas: branco Unicode que não é caractere de controle."""

    return char.isspace() and unicodedata.category(char) != "Cc"


def _strip_spaces(name: str) -> str:
    start, end = 0, len(name)
    while start < end and _is_space(name[start]):
        start += 1
    while end > start and _is_space(name[end - 1]):
        end -= 1
    return name[start:end]


def normalize_category_name(name: str) -> str:
    """O nome a gravar: sem os espacos do comeco e do fim, conferido.

    - de 1 a 40 pontos de codigo depois de tirar os espacos das pontas (brancos que
      nao sao caractere de controle);
    - sem caractere de controle (categoria Unicode `Cc`), nem quebra de linha nem
      tabulacao. Os de formatacao (`Cf`), como o que une emoji compostos, sao aceitos.
    """

    stripped = _strip_spaces(name)
    if not name.strip():
        raise InvalidCategoryNameError(CategoryNameProblem.BLANK)
    if len(stripped) > MAX_CATEGORY_NAME_LENGTH:
        raise InvalidCategoryNameError(CategoryNameProblem.TOO_LONG)
    # Conferido no nome inteiro, e as pontas só perdem espaços: a tabulação ou a
    # quebra de linha numa ponta também é recusada (contrato: sem caractere de controle).
    if any(unicodedata.category(char) == "Cc" for char in stripped):
        raise InvalidCategoryNameError(CategoryNameProblem.CONTROL_CHARACTER)
    return stripped


def category_name_key(name: str) -> str:
    """Chave do nome repetido: NFKC, espacos internos reduzidos a um e `casefold()`."""

    return " ".join(unicodedata.normalize("NFKC", name).split()).casefold()


@dataclass(frozen=True, slots=True)
class CategoryRef:
    """Categoria so com o identificador e o nome (`MessageCategoryRef`)."""

    id: str
    name: str


@dataclass(frozen=True, slots=True)
class ViewerMarks:
    """Marcacoes pessoais de uma pessoa numa mensagem (`MessageViewerMarks`).

    As categorias vem da mais antiga para a mais nova, como a lista de categorias.
    """

    favorite: bool = False
    categories: tuple[CategoryRef, ...] = ()


NO_MARKS = ViewerMarks()


class PinRefusal(StrEnum):
    """Por que a fixacao e recusada (pesquisa da SPEC-034, R2; ADR-063, item 6)."""

    # Canal sem `chat.channels.manage` (fora o dono do canal manual): HTTP 403 `FORBIDDEN`,
    # com `requiredPermission`.
    MISSING_PERMISSION = "missingPermission"
    # Grupo sem ser o dono ou conversa so leitura: HTTP 409
    # `CONVERSATION_ACTION_NOT_ALLOWED`.
    NOT_ALLOWED = "notAllowed"


def can_pin_messages(shape: ConversationShape, context: ViewerContext) -> bool:
    """Se fixa e desafixa mensagens na conversa (`ConversationViewer.canPinMessages`).

    - conversa 1 pra 1: os dois participantes;
    - grupo: o dono vigente;
    - canal manual: o dono vigente ou quem tem `chat.channels.manage` (ADR-063, item 4);
    - canal geral e da propriedade: quem tem `chat.channels.manage`;
    - sempre falso na conversa so leitura.

    A participacao vigente e conferida por quem chama, como em `can_publish`.
    """

    if is_read_only(shape, context):
        return False
    if shape.type is ConversationType.DIRECT:
        return True
    if shape.is_managed and context.role is ParticipantRole.OWNER:
        return True
    if shape.type is ConversationType.GROUP:
        return False
    return context.has_channels_manage


def pin_refusal(shape: ConversationShape, context: ViewerContext) -> PinRefusal | None:
    """Recusa da fixacao pela mesma regra de `can_pin_messages`, sem regra nova.

    No canal sem a permissao (e sem ser o dono do canal manual), a resposta e o 403 mesmo
    na conversa so leitura: a permissao e conferida antes da regra da conversa, como no
    `sendMessage` (decisao da Fase 2 do plano). Devolve `None` exatamente quando
    `can_pin_messages` e verdadeiro.
    """

    if can_pin_messages(shape, context):
        return None
    if shape.type is ConversationType.CHANNEL and not context.has_channels_manage:
        return PinRefusal.MISSING_PERMISSION
    return PinRefusal.NOT_ALLOWED
