"""Repositório PostgreSQL do silêncio das conversas (`conversation_mutes`) e do total de
não lidas - SPEC-028, T005 (pesquisa R1 e R2; decisões D1 e D2).

- Silêncio vigente: o do período de participação vigente (`left_at IS NULL`), com
  `duration = 'always'` ou `muted_until > now()`, o relógio do banco. O vencido fica na
  tabela até o próximo silêncio do período o substituir; não há rotina de limpeza.
- A gravação lê `clock_timestamp()` uma vez para `muted_at` e `muted_until`, para os dois
  baterem com o prazo (`mute_until`).
- Não lidas de uma conversa: `last_seq - last_read_seq`, menos as respostas em thread
  nesse intervalo, que ficam fora da lista principal (SPEC-030, N7). O índice parcial
  `ix_messages_thread_seq` acha essas respostas sem varrer a conversa.
- Total de não lidas: soma das não lidas dos períodos vigentes, sem as conversas
  silenciadas e só com `request_status` aceito ou nulo (SPEC-023): as conversas em
  Solicitações, em Arquivadas ou excluídas não entram.
- Quem recebe o aviso da mensagem (T036): os períodos vigentes, com as não lidas e se o
  silêncio vale agora.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.domain.mute import ConversationMute, MuteDuration, mute_until
from chat_api.domain.notification_rules import RecipientFacts
from chat_api.infrastructure.database.models import ConversationMuteModel

# Silêncio que vale agora, na linha `m` de `conversation_mutes`.
_ACTIVE_MUTE = "(m.duration = 'always' OR m.muted_until > now())"

# Não lidas do período `p` na conversa `c`, sem as respostas em thread (SPEC-030, N7).
_UNREAD = """GREATEST(
    c.last_seq - p.last_read_seq - (
        SELECT count(*) FROM messages AS t
        WHERE t.conversation_id = c.id
          AND t.thread_root_id IS NOT NULL
          AND t.seq > p.last_read_seq
          AND t.seq <= c.last_seq
    ),
    0
)"""


class PostgresMuteRepository:
    """Lê e grava o silêncio na sessão recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def save(
        self, conversation_id: str, user_id: str, duration: MuteDuration
    ) -> ConversationMute | None:
        participant_id = self._current_participant_id(conversation_id, user_id)
        if participant_id is None:
            return None
        muted_at: datetime = self._session.execute(select(func.clock_timestamp())).scalar_one()
        until = mute_until(duration, muted_at)
        values = {"duration": duration.value, "muted_until": until, "muted_at": muted_at}
        self._session.execute(
            insert(ConversationMuteModel)
            .values(participant_id=participant_id, **values)
            .on_conflict_do_update(index_elements=["participant_id"], set_=values)
        )
        return ConversationMute(duration, until)

    def delete(self, conversation_id: str, user_id: str) -> bool:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return False
        # Apaga também o vencido; devolve se o apagado ainda valia.
        active = self._session.execute(
            text(
                f"""
                DELETE FROM conversation_mutes AS m
                USING conversation_participants AS p
                WHERE m.participant_id = p.id
                  AND p.conversation_id = :conversation_id
                  AND p.user_id = :user_id
                  AND p.left_at IS NULL
                RETURNING {_ACTIVE_MUTE} AS active
                """
            ),
            {"conversation_id": parsed, "user_id": user_id},
        ).scalar_one_or_none()
        return bool(active)

    def current_for(
        self, user_id: str, conversation_ids: Sequence[str]
    ) -> dict[str, ConversationMute]:
        parsed = [p for p in (_parse_uuid(c) for c in conversation_ids) if p is not None]
        if not parsed:
            return {}
        rows = self._session.execute(
            text(
                f"""
                SELECT p.conversation_id, m.duration, m.muted_until
                FROM conversation_mutes AS m
                JOIN conversation_participants AS p ON p.id = m.participant_id
                WHERE p.user_id = :user_id
                  AND p.left_at IS NULL
                  AND p.conversation_id = ANY(:conversation_ids)
                  AND {_ACTIVE_MUTE}
                """
            ),
            {"user_id": user_id, "conversation_ids": parsed},
        ).all()
        return {
            str(row.conversation_id): ConversationMute(MuteDuration(row.duration), row.muted_until)
            for row in rows
        }

    def unread_total(self, user_id: str) -> int:
        total = self._session.execute(
            text(
                f"""
                SELECT COALESCE(SUM({_UNREAD}), 0)
                FROM conversation_participants AS p
                JOIN conversations AS c ON c.id = p.conversation_id
                WHERE p.user_id = :user_id
                  AND p.left_at IS NULL
                  AND (p.request_status IS NULL OR p.request_status = 'accepted')
                  AND NOT EXISTS (
                      SELECT 1 FROM conversation_mutes AS m
                      WHERE m.participant_id = p.id AND {_ACTIVE_MUTE}
                  )
                """
            ),
            {"user_id": user_id},
        ).scalar_one()
        return int(total)

    def unread_counts(self, user_id: str, conversation_ids: Sequence[str]) -> dict[str, int]:
        parsed = [item for item in map(_parse_uuid, conversation_ids) if item is not None]
        if not parsed:
            return {}
        rows = self._session.execute(
            text(
                f"""
                SELECT p.conversation_id, {_UNREAD} AS unread
                FROM conversation_participants AS p
                JOIN conversations AS c ON c.id = p.conversation_id
                WHERE p.user_id = :user_id
                  AND p.left_at IS NULL
                  AND p.conversation_id = ANY(:conversation_ids)
                """
            ),
            {"user_id": user_id, "conversation_ids": parsed},
        ).all()
        return {str(row.conversation_id): int(row.unread) for row in rows}

    def notification_recipients(self, conversation_id: str) -> list[RecipientFacts]:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return []
        rows = self._session.execute(
            text(
                f"""
                SELECT p.user_id,
                       {_UNREAD} AS unread,
                       EXISTS (
                           SELECT 1 FROM conversation_mutes AS m
                           WHERE m.participant_id = p.id AND {_ACTIVE_MUTE}
                       ) AS muted
                FROM conversation_participants AS p
                JOIN conversations AS c ON c.id = p.conversation_id
                WHERE p.conversation_id = :conversation_id
                  AND p.left_at IS NULL
                ORDER BY p.user_id
                """
            ),
            {"conversation_id": parsed},
        ).all()
        return [RecipientFacts(row.user_id, int(row.unread), bool(row.muted)) for row in rows]

    def _current_participant_id(self, conversation_id: str, user_id: str) -> uuid.UUID | None:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return None
        return self._session.execute(
            text(
                """
                SELECT id FROM conversation_participants
                WHERE conversation_id = :conversation_id
                  AND user_id = :user_id
                  AND left_at IS NULL
                """
            ),
            {"conversation_id": parsed, "user_id": user_id},
        ).scalar_one_or_none()


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except ValueError:
        return None
