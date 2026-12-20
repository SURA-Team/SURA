"""Entradas e saidas das reacoes (SPEC-030, T024), em camelCase (ADR-010): `SetReactionInput`,
a consulta de `listMessageReactions` e `MessageReactionList` do Contrato OpenAPI de Chat.

O tamanho do emoji e conferido aqui; a regra do emoji fica no dominio
(`domain/reaction.py`), com a mesma resposta 400 no campo `emoji` (ADR-011).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import Field, StringConstraints

from chat_api.api.schemas.conversations import present_profile
from chat_api.api.schemas.messages import present_reaction_summary
from chat_api.api.validation import StrictModel
from chat_api.application.reaction_service import (
    DEFAULT_REACTIONS_PAGE_LIMIT,
    MAX_REACTIONS_PAGE_LIMIT,
    ReactionListView,
)

EMOJI_MAX_LENGTH = 32


class SetReactionInput(StrictModel):
    emoji: Annotated[str, StringConstraints(min_length=1, max_length=EMOJI_MAX_LENGTH)]


class ReactionsQuery(StrictModel):
    """`emoji`, `cursor` e `limit` de `listMessageReactions`."""

    emoji: Annotated[str, StringConstraints(min_length=1, max_length=EMOJI_MAX_LENGTH)] | None = (
        None
    )
    cursor: Annotated[str, StringConstraints(min_length=1, max_length=512)] | None = None
    limit: int = Field(
        default=DEFAULT_REACTIONS_PAGE_LIMIT, ge=1, le=MAX_REACTIONS_PAGE_LIMIT
    )


def present_reaction_list(view: ReactionListView) -> dict[str, Any]:
    """O `data` de `MessageReactionList`."""

    return {
        "summary": [present_reaction_summary(item) for item in view.summary],
        "items": [
            {
                "emoji": item.emoji,
                "user": present_profile(item.user),
                "reactedAt": _datetime(item.reacted_at),
            }
            for item in view.items
        ],
        "nextCursor": view.next_cursor,
    }


def _datetime(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
