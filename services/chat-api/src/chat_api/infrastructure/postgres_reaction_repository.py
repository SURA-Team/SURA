"""Reacoes das mensagens no PostgreSQL (SPEC-030, T021; modelo de dados,
`message_reactions`; pesquisa R1).

- Gravar e trocar e uma instrucao so: `INSERT ... ON CONFLICT (message_id, user_id) DO
  UPDATE`, que so atualiza quando o emoji muda. A troca atualiza o emoji e `created_at`,
  para a lista de quem reagiu (modelo de dados). Duas reacoes da mesma pessoa ao mesmo
  tempo nao criam duas linhas: a chave garante uma por pessoa por mensagem.
- A contagem de uma pagina de mensagens vem de uma consulta agregada por
  `message_id IN (...)`, nunca de uma consulta por mensagem.
- `created_at` usa `clock_timestamp()`: duas reacoes na mesma transacao de teste ficam em
  ordem.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, delete, func, or_, select, text, tuple_
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import (
    ReactionChange,
    ReactionPageRecord,
)
from chat_api.domain.reaction import ReactionCount, ReactionRow
from chat_api.infrastructure.database.models import MessageReactionModel


class PostgresReactionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, message_id: str, user_id: str, emoji: str) -> ReactionChange:
        row = self._session.execute(
            text(
                """
                INSERT INTO message_reactions (message_id, user_id, emoji, created_at)
                VALUES (:message_id, :user_id, :emoji, clock_timestamp())
                ON CONFLICT (message_id, user_id) DO UPDATE
                    SET emoji = EXCLUDED.emoji, created_at = EXCLUDED.created_at
                    WHERE message_reactions.emoji <> EXCLUDED.emoji
                RETURNING (xmax = 0) AS inserted
                """
            ),
            {"message_id": uuid.UUID(message_id), "user_id": user_id, "emoji": emoji},
        ).first()
        if row is None:
            return ReactionChange.UNCHANGED
        return ReactionChange.SET if row.inserted else ReactionChange.CHANGE

    def delete(self, message_id: str, user_id: str) -> bool:
        result = self._session.execute(
            delete(MessageReactionModel).where(
                MessageReactionModel.message_id == uuid.UUID(message_id),
                MessageReactionModel.user_id == user_id,
            )
        )
        return bool(result.rowcount)

    def counts_for(self, message_ids: Sequence[str]) -> dict[str, list[ReactionCount]]:
        parsed = _parse_all(message_ids)
        if not parsed:
            return {}
        rows = self._session.execute(
            select(
                MessageReactionModel.message_id,
                MessageReactionModel.emoji,
                func.count().label("count"),
                func.min(MessageReactionModel.created_at).label("first_reacted_at"),
            )
            .where(MessageReactionModel.message_id.in_(parsed))
            .group_by(MessageReactionModel.message_id, MessageReactionModel.emoji)
        ).all()
        counts: dict[str, list[ReactionCount]] = {}
        for row in rows:
            counts.setdefault(str(row.message_id), []).append(
                ReactionCount(row.emoji, int(row.count), row.first_reacted_at)
            )
        return counts

    def mine_for(self, user_id: str, message_ids: Sequence[str]) -> dict[str, str]:
        parsed = _parse_all(message_ids)
        if not parsed:
            return {}
        rows = self._session.execute(
            select(MessageReactionModel.message_id, MessageReactionModel.emoji).where(
                MessageReactionModel.message_id.in_(parsed),
                MessageReactionModel.user_id == user_id,
            )
        ).all()
        return {str(message_id): emoji for message_id, emoji in rows}

    def list_page(
        self,
        message_id: str,
        emoji: str | None,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> ReactionPageRecord:
        statement = select(MessageReactionModel).where(
            MessageReactionModel.message_id == uuid.UUID(message_id)
        )
        if emoji is not None:
            statement = statement.where(MessageReactionModel.emoji == emoji)
        if after is not None:
            reacted_at, user_id = after
            # Da mais recente para a mais antiga; em empate, pelo `user_id` decrescente.
            statement = statement.where(
                or_(
                    MessageReactionModel.created_at < reacted_at,
                    and_(
                        MessageReactionModel.created_at == reacted_at,
                        MessageReactionModel.user_id < user_id,
                    ),
                )
            )
        models = list(
            self._session.execute(
                statement.order_by(
                    tuple_(MessageReactionModel.created_at, MessageReactionModel.user_id).desc()
                ).limit(limit + 1)
            ).scalars()
        )
        items = tuple(
            ReactionRow(
                message_id=str(model.message_id),
                user_id=model.user_id,
                emoji=model.emoji,
                created_at=model.created_at,
            )
            for model in models[:limit]
        )
        return ReactionPageRecord(items=items, has_more=len(models) > limit)


def _parse_all(values: Sequence[str]) -> list[uuid.UUID]:
    parsed: list[uuid.UUID] = []
    for value in values:
        try:
            parsed.append(uuid.UUID(value))
        except (ValueError, AttributeError, TypeError):
            continue
    return parsed
