"""Regras puras das mencoes de uma mensagem (SPEC-030, historia 2; pesquisa R3; plano, N3 e
N4).

Sem banco nem HTTP.

- **Formato (N3).** Lista de ate 50 itens `{type, userId?, offset, length}`, guardada em
  `messages.mentions`. `offset` e `length` contam pontos de codigo Unicode de `body` (o
  indice de `str` do Python), como o aparelho. O trecho comeca com `@`, cabe em `body` e
  nao se sobrepoe a outro.
- **`type: user`.** `userId` de participante vigente da conversa que nao seja o autor;
  senao, `MentionNotParticipantError` (HTTP 400, `details.reason =
  mention_not_participant`), sem dizer se a pessoa existe.
- **`type: everyone` (`@todos`, N4, DEC-008 q1).** Sem `userId`. Vale em grupo, de
  qualquer participante, e em canal, so de quem publica; nunca na conversa 1 pra 1. Senao,
  `EveryoneNotAllowedError` (HTTP 403 `MENTION_NOT_ALLOWED`, `details.reason =
  everyone_not_allowed`). No canal, a regra do envio ja recusa quem nao publica antes; a
  conferencia aqui fica para o caso de essa regra mudar (SC-003).
- Texto com `@` sem item na lista e texto comum (cenario 2.5).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from chat_api.domain.conversation import ConversationType

MENTIONS_MAX_ITEMS = 50
MENTION_MIN_LENGTH = 2
MENTION_PREFIX = "@"


class MentionType(StrEnum):
    USER = "user"
    EVERYONE = "everyone"


class InvalidMentionError(ValueError):
    """Item fora do formato (HTTP 400 `VALIDATION_ERROR` no campo `mentions`)."""


class MentionNotParticipantError(ValueError):
    """`type: user` de quem nao participa hoje, ou do proprio autor (HTTP 400,
    `details.reason = mention_not_participant`)."""


class EveryoneNotAllowedError(ValueError):
    """`@todos` fora de grupo e de canal, ou em canal por quem nao publica (HTTP 403
    `MENTION_NOT_ALLOWED`, `details.reason = everyone_not_allowed`)."""


@dataclass(frozen=True, slots=True)
class MentionInput:
    type: MentionType
    offset: int
    length: int
    user_id: str | None = None


@dataclass(frozen=True, slots=True)
class MentionFacts:
    """O que o envio e a edicao entregam ao dominio: a lista final, gravada como esta, e as
    duas entradas do push da SPEC-028 (R12 dela)."""

    stored: tuple[dict[str, object], ...] | None
    mentioned_user_ids: tuple[str, ...]
    mentions_everyone: bool


NO_MENTIONS = MentionFacts(stored=None, mentioned_user_ids=(), mentions_everyone=False)


def validate_mentions(
    body: str,
    items: Sequence[MentionInput],
    *,
    conversation_type: ConversationType,
    author_user_id: str,
    participant_user_ids: Iterable[str],
    author_can_publish: bool,
) -> MentionFacts:
    """Confere as mencoes de `body` e devolve a lista na ordem do texto."""

    if not items:
        return NO_MENTIONS
    if len(items) > MENTIONS_MAX_ITEMS:
        raise InvalidMentionError("mentions")

    ordered = sorted(items, key=lambda item: item.offset)
    end_of_previous = 0
    for item in ordered:
        _check_span(body, item, end_of_previous)
        end_of_previous = item.offset + item.length

    participants = frozenset(participant_user_ids)
    mentioned: list[str] = []
    everyone = False
    stored: list[dict[str, object]] = []
    for item in ordered:
        if item.type is MentionType.EVERYONE:
            if item.user_id is not None:
                raise InvalidMentionError("mentions")
            if not _everyone_allowed(conversation_type, author_can_publish):
                raise EveryoneNotAllowedError("everyone_not_allowed")
            everyone = True
            stored.append(
                {"type": MentionType.EVERYONE.value, "offset": item.offset, "length": item.length}
            )
            continue
        if not item.user_id:
            raise InvalidMentionError("mentions")
        if item.user_id == author_user_id or item.user_id not in participants:
            raise MentionNotParticipantError("mention_not_participant")
        if item.user_id not in mentioned:
            mentioned.append(item.user_id)
        stored.append(
            {
                "type": MentionType.USER.value,
                "userId": item.user_id,
                "offset": item.offset,
                "length": item.length,
            }
        )
    return MentionFacts(
        stored=tuple(stored), mentioned_user_ids=tuple(mentioned), mentions_everyone=everyone
    )


def _check_span(body: str, item: MentionInput, end_of_previous: int) -> None:
    if item.offset < 0 or item.length < MENTION_MIN_LENGTH:
        raise InvalidMentionError("mentions")
    if item.offset < end_of_previous:
        # Trecho que se sobrepoe ao anterior.
        raise InvalidMentionError("mentions")
    end = item.offset + item.length
    if end > len(body) or body[item.offset] != MENTION_PREFIX:
        raise InvalidMentionError("mentions")


def _everyone_allowed(conversation_type: ConversationType, author_can_publish: bool) -> bool:
    if conversation_type is ConversationType.GROUP:
        return True
    if conversation_type is ConversationType.CHANNEL:
        return author_can_publish
    return False
