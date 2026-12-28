"""Regras puras da reacao a uma mensagem (SPEC-030, historia 1; pesquisa R1; plano, N1 e
N12).

Sem banco nem HTTP.

- **Emoji (N1).** Sem dependencia nova: a biblioteca padrao nao tem a propriedade
  "emoji". O valor e um agrupamento de 1 a 16 pontos de codigo, so de simbolos (`So`), tons
  de pele (`Sk`), a juncao `U+200D`, o seletor de variacao `U+FE0F`, o `U+20E3` do teclado
  e os indicadores regionais das bandeiras; o digito, `#` ou `*` so vale seguido de
  `U+FE0F`/`U+20E3` (teclado). Letra, numero solto, espaco e controle sao recusados. A
  regra deixa passar um simbolo que nao e emoji (por exemplo `©`, de categoria `So`): e
  aceitavel, porque nada executa o valor e o aparelho so o desenha.
- **Quem reage (N12).** Participante vigente que le a mensagem, na conversa que aceita
  acao. A regra **nao** olha `canPublish`: quem so le o canal geral reage (DEC-003 q2), e
  quem nao foi liberado no canal manual tambem (plano, pendencia 4 da PO). A conversa so
  leitura, a 1 pra 1 fechada pelo perfil restrito e o colaborador que nao esta ativo no
  Chat recusam, como o envio.
- **Contagem.** Por emoji, da mais usada para a menos usada e, em empate, da primeira
  reacao mais antiga.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from chat_api.domain.conversation import (
    ConversationShape,
    ViewerContext,
    is_read_only,
    is_restricted_by_counterpart,
)

EMOJI_MAX_CODE_POINTS = 16
ZERO_WIDTH_JOINER = "\u200d"
VARIATION_SELECTOR = "\ufe0f"
KEYCAP = "\u20e3"
REGIONAL_INDICATOR_FIRST = 0x1F1E6
REGIONAL_INDICATOR_LAST = 0x1F1FF
KEYCAP_BASES = frozenset("0123456789#*")


class InvalidEmojiError(ValueError):
    """Emoji recusado (HTTP 400 `VALIDATION_ERROR` no campo `emoji`)."""


def _is_regional_indicator(char: str) -> bool:
    return REGIONAL_INDICATOR_FIRST <= ord(char) <= REGIONAL_INDICATOR_LAST


def validate_emoji(value: str) -> str:
    """Confere o emoji e o devolve sem alteracao; senao, `InvalidEmojiError`."""

    if not value or len(value) > EMOJI_MAX_CODE_POINTS:
        raise InvalidEmojiError("emoji")
    has_symbol = False
    for index, char in enumerate(value):
        if char in KEYCAP_BASES:
            # So o teclado: a base seguida do seletor e/ou do `U+20E3`.
            following = value[index + 1 : index + 3]
            if KEYCAP not in following:
                raise InvalidEmojiError("emoji")
            has_symbol = True
            continue
        if char in (ZERO_WIDTH_JOINER, VARIATION_SELECTOR, KEYCAP):
            continue
        if _is_regional_indicator(char):
            has_symbol = True
            continue
        category = unicodedata.category(char)
        if category == "So":
            has_symbol = True
            continue
        if category == "Sk" and has_symbol:
            # Tom de pele so depois do emoji que ele modifica.
            continue
        raise InvalidEmojiError("emoji")
    if not has_symbol:
        raise InvalidEmojiError("emoji")
    return value


def reaction_allowed(
    shape: ConversationShape, context: ViewerContext, *, reactor_active: bool
) -> bool:
    """Se a conversa aceita a reacao de quem pede (N12); a falta e HTTP 409
    `CONVERSATION_ACTION_NOT_ALLOWED`.

    Nao olha `canPublish` nem `chat.generalChannel.publish`: quem so le reage.
    """

    if not reactor_active:
        return False
    if is_read_only(shape, context):
        return False
    return not is_restricted_by_counterpart(shape, context)


@dataclass(frozen=True, slots=True)
class ReactionRow:
    """Uma reacao gravada (`message_reactions`)."""

    message_id: str
    user_id: str
    emoji: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class ReactionCount:
    """Total de um emoji numa mensagem (`MessageReactionSummary` sem `reactedByMe`)."""

    emoji: str
    count: int
    first_reacted_at: datetime


def order_counts(counts: Iterable[ReactionCount]) -> list[ReactionCount]:
    """Da mais usada para a menos usada; em empate, a primeira reacao mais antiga, e o
    proprio emoji por ultimo, para a ordem nao depender do banco."""

    return sorted(counts, key=lambda c: (-c.count, c.first_reacted_at, c.emoji))
