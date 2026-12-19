"""Repositorio PostgreSQL dos recibos de entrega e leitura (`message_receipts`) - SPEC-025.

Modelo de dados, "Gravacao dos recibos":

- toda gravacao e `INSERT ... ON CONFLICT (message_id, recipient_user_id)`, que so
  preenche o que esta nulo: `delivered_at` e `read_at` nunca voltam nem mudam de valor;
- a data e hora e a do relogio do banco (`clock_timestamp()`), o mesmo que grava o
  `created_at` das mensagens, lida uma vez por instrucao;
- so mensagens de outro autor, gravadas a partir do `joined_at` do periodo vigente de
  quem recebe (DEC-017 q3). O tipo da conversa (nunca canal, FR-004) e conferido pelo
  `ReceiptService` antes de chamar;
- `delivered_seq` so avanca, limitado ao `last_seq` da conversa (pesquisa R2 e R4).

Nada aqui manda o aviso `receipts`: o `ReceiptService` o envia na mesma transacao quando
algum recibo mudou.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import bindparam, text
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import (
    MessageReceipts,
    ReceiptChange,
    ReceiptCounts,
    RecipientReceipt,
)
from chat_api.domain.receipts import ParticipationPeriod, Receipt

# Mensagens de outro autor no intervalo, gravadas desde a entrada do periodo vigente.
_RANGE_MESSAGES = """
    SELECT m.id, m.conversation_id
    FROM messages AS m
    JOIN conversation_participants AS p
      ON p.conversation_id = m.conversation_id
     AND p.user_id = :recipient
     AND p.left_at IS NULL
    WHERE m.conversation_id = :conversation_id
      AND m.seq > :after_seq
      AND m.seq <= :up_to_seq
      AND m.author_user_id <> :recipient
      AND m.created_at >= p.joined_at
"""

# Recibos que mudaram, com o intervalo de `seq` das mensagens.
_CHANGED_RANGE = """
    SELECT min(m.seq) AS from_seq, max(m.seq) AS to_seq, count(*) AS messages
    FROM changed JOIN messages AS m ON m.id = changed.message_id
"""


class PostgresReceiptRepository:
    """Le e grava os recibos na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def record_delivery(
        self, conversation_id: str, message_id: str, recipient_user_id: str
    ) -> bool:
        conversation_uuid = _parse_uuid(conversation_id)
        message_uuid = _parse_uuid(message_id)
        if conversation_uuid is None or message_uuid is None:
            return False
        inserted = self._session.execute(
            text(
                """
                INSERT INTO message_receipts
                    (message_id, recipient_user_id, conversation_id, delivered_at)
                SELECT m.id, :recipient, m.conversation_id, clock_timestamp()
                FROM messages AS m
                JOIN conversation_participants AS p
                  ON p.conversation_id = m.conversation_id
                 AND p.user_id = :recipient
                 AND p.left_at IS NULL
                WHERE m.id = :message_id
                  AND m.conversation_id = :conversation_id
                  AND m.author_user_id <> :recipient
                  AND m.created_at >= p.joined_at
                ON CONFLICT (message_id, recipient_user_id) DO NOTHING
                RETURNING message_id
                """
            ),
            {
                "conversation_id": conversation_uuid,
                "message_id": message_uuid,
                "recipient": recipient_user_id,
            },
        ).first()
        return inserted is not None

    def record_delivery_up_to(
        self, conversation_id: str, recipient_user_id: str, up_to_seq: int
    ) -> ReceiptChange | None:
        conversation_uuid = _parse_uuid(conversation_id)
        if conversation_uuid is None:
            return None
        # A linha da participacao travada serializa as entregas implicitas do colaborador
        # na conversa: cada uma grava so o que a anterior nao gravou.
        current = self._session.execute(
            text(
                """
                SELECT p.id, p.delivered_seq, LEAST(:up_to_seq, c.last_seq) AS target
                FROM conversation_participants AS p
                JOIN conversations AS c ON c.id = p.conversation_id
                WHERE p.conversation_id = :conversation_id
                  AND p.user_id = :recipient
                  AND p.left_at IS NULL
                FOR UPDATE OF p
                """
            ),
            {
                "conversation_id": conversation_uuid,
                "recipient": recipient_user_id,
                "up_to_seq": up_to_seq,
            },
        ).first()
        if current is None or current.target <= current.delivered_seq:
            return None
        change = self._changed_range(
            f"""
            WITH now_ AS (SELECT clock_timestamp() AS at),
            changed AS (
                INSERT INTO message_receipts
                    (message_id, recipient_user_id, conversation_id, delivered_at)
                SELECT r.id, :recipient, r.conversation_id, now_.at
                FROM ({_RANGE_MESSAGES}) AS r, now_
                ON CONFLICT (message_id, recipient_user_id) DO NOTHING
                RETURNING message_id
            )
            {_CHANGED_RANGE}
            """,
            {
                "conversation_id": conversation_uuid,
                "recipient": recipient_user_id,
                "after_seq": current.delivered_seq,
                "up_to_seq": current.target,
            },
        )
        self._session.execute(
            text("UPDATE conversation_participants SET delivered_seq = :seq WHERE id = :id"),
            {"seq": current.target, "id": current.id},
        )
        return change

    def record_read(
        self,
        conversation_id: str,
        recipient_user_id: str,
        after_seq: int,
        up_to_seq: int,
        *,
        hide_read: bool = False,
    ) -> ReceiptChange | None:
        conversation_uuid = _parse_uuid(conversation_id)
        if conversation_uuid is None or up_to_seq <= after_seq:
            return None
        params = {
            "conversation_id": conversation_uuid,
            "recipient": recipient_user_id,
            "after_seq": after_seq,
            "up_to_seq": up_to_seq,
        }
        if hide_read:
            # Solicitacoes (DEC-015 q6, decisao D4): so a entrega; a leitura espera o aceite.
            statement = f"""
                WITH now_ AS (SELECT clock_timestamp() AS at),
                changed AS (
                    INSERT INTO message_receipts
                        (message_id, recipient_user_id, conversation_id, delivered_at)
                    SELECT r.id, :recipient, r.conversation_id, now_.at
                    FROM ({_RANGE_MESSAGES}) AS r, now_
                    ON CONFLICT (message_id, recipient_user_id) DO NOTHING
                    RETURNING message_id
                )
                {_CHANGED_RANGE}
            """
        else:
            # A leitura grava tambem a entrega que faltava, com a mesma hora (pesquisa R3).
            statement = f"""
                WITH now_ AS (SELECT clock_timestamp() AS at),
                changed AS (
                    INSERT INTO message_receipts AS mr
                        (message_id, recipient_user_id, conversation_id, delivered_at,
                         read_at)
                    SELECT r.id, :recipient, r.conversation_id, now_.at, now_.at
                    FROM ({_RANGE_MESSAGES}) AS r, now_
                    ON CONFLICT (message_id, recipient_user_id) DO UPDATE
                        SET read_at = GREATEST(mr.delivered_at, EXCLUDED.read_at)
                        WHERE mr.read_at IS NULL
                    RETURNING message_id
                )
                {_CHANGED_RANGE}
            """
        change = self._changed_range(statement, params)
        self._advance_delivered_seq(conversation_uuid, recipient_user_id, up_to_seq)
        return change

    def record_read_on_accept(
        self, conversation_id: str, recipient_user_id: str
    ) -> ReceiptChange | None:
        conversation_uuid = _parse_uuid(conversation_id)
        if conversation_uuid is None:
            return None
        return self._changed_range(
            """
            WITH now_ AS (SELECT clock_timestamp() AS at),
            changed AS (
                UPDATE message_receipts AS mr
                SET read_at = GREATEST(mr.delivered_at, now_.at)
                FROM now_, messages AS m, conversation_participants AS p
                WHERE mr.conversation_id = :conversation_id
                  AND mr.recipient_user_id = :recipient
                  AND mr.read_at IS NULL
                  AND m.id = mr.message_id
                  AND p.conversation_id = mr.conversation_id
                  AND p.user_id = mr.recipient_user_id
                  AND p.left_at IS NULL
                  AND m.seq <= p.last_read_seq
                RETURNING mr.message_id
            )
            """
            + _CHANGED_RANGE,
            {"conversation_id": conversation_uuid, "recipient": recipient_user_id},
        )

    def counts_for_messages(
        self, conversation_id: str, message_ids: Sequence[str]
    ) -> dict[str, ReceiptCounts]:
        conversation_uuid = _parse_uuid(conversation_id)
        parsed = [u for u in (_parse_uuid(m) for m in message_ids) if u is not None]
        if conversation_uuid is None or not parsed:
            return {}
        # Participantes do envio que continuam (DEC-053 q1): o periodo que cobre o
        # `created_at` da mensagem, ainda aberto, menos o autor.
        rows = self._session.execute(
            text(
                """
                SELECT m.id AS message_id,
                       count(p.id) AS counting,
                       count(r.delivered_at) AS delivered,
                       count(r.read_at) AS read
                FROM messages AS m
                LEFT JOIN conversation_participants AS p
                  ON p.conversation_id = m.conversation_id
                 AND p.user_id <> m.author_user_id
                 AND p.joined_at <= m.created_at
                 AND p.left_at IS NULL
                LEFT JOIN message_receipts AS r
                  ON r.message_id = m.id
                 AND r.recipient_user_id = p.user_id
                WHERE m.conversation_id = :conversation_id
                  AND m.id IN :message_ids
                GROUP BY m.id
                """
            ).bindparams(bindparam("message_ids", expanding=True)),
            {"conversation_id": conversation_uuid, "message_ids": parsed},
        )
        return {
            str(row.message_id): ReceiptCounts(
                counting=row.counting, delivered=row.delivered, read=row.read
            )
            for row in rows
        }

    def message_receipts(self, conversation_id: str, message_id: str) -> MessageReceipts:
        conversation_uuid = _parse_uuid(conversation_id)
        message_uuid = _parse_uuid(message_id)
        if conversation_uuid is None or message_uuid is None:
            return MessageReceipts(periods=(), receipts={})
        periods = tuple(
            ParticipationPeriod(user_id=row.user_id, joined_at=row.joined_at, left_at=row.left_at)
            for row in self._session.execute(
                text(
                    """
                    SELECT p.user_id, p.joined_at, p.left_at
                    FROM conversation_participants AS p
                    JOIN messages AS m ON m.conversation_id = p.conversation_id
                    WHERE m.id = :message_id
                      AND p.conversation_id = :conversation_id
                      AND p.joined_at <= m.created_at
                      AND (p.left_at IS NULL OR p.left_at > m.created_at)
                    """
                ),
                {"conversation_id": conversation_uuid, "message_id": message_uuid},
            )
        )
        receipts = {
            row.recipient_user_id: Receipt(delivered_at=row.delivered_at, read_at=row.read_at)
            for row in self._session.execute(
                text(
                    """
                    SELECT recipient_user_id, delivered_at, read_at
                    FROM message_receipts
                    WHERE message_id = :message_id AND conversation_id = :conversation_id
                    """
                ),
                {"conversation_id": conversation_uuid, "message_id": message_uuid},
            )
        }
        return MessageReceipts(periods=periods, receipts=receipts)

    def recipient_receipts(
        self,
        conversation_id: str,
        recipient_user_id: str,
        from_seq: int,
        to_seq: int,
        author_user_ids: Sequence[str],
    ) -> list[RecipientReceipt]:
        conversation_uuid = _parse_uuid(conversation_id)
        if conversation_uuid is None or not author_user_ids or to_seq < from_seq:
            return []
        rows = self._session.execute(
            text(
                """
                SELECT m.id, m.seq, m.author_user_id, r.delivered_at, r.read_at
                FROM message_receipts AS r
                JOIN messages AS m ON m.id = r.message_id
                WHERE r.conversation_id = :conversation_id
                  AND r.recipient_user_id = :recipient
                  AND m.seq BETWEEN :from_seq AND :to_seq
                  AND m.author_user_id IN :authors
                  AND m.deleted_at IS NULL
                ORDER BY m.seq
                """
            ).bindparams(bindparam("authors", expanding=True)),
            {
                "conversation_id": conversation_uuid,
                "recipient": recipient_user_id,
                "from_seq": from_seq,
                "to_seq": to_seq,
                "authors": list(author_user_ids),
            },
        )
        return [
            RecipientReceipt(
                message_id=str(row.id),
                seq=row.seq,
                author_user_id=row.author_user_id,
                delivered_at=row.delivered_at,
                read_at=row.read_at,
            )
            for row in rows
        ]

    def _changed_range(self, statement: str, params: dict[str, Any]) -> ReceiptChange | None:
        row = self._session.execute(text(statement), params).one()
        if not row.messages:
            return None
        return ReceiptChange(from_seq=row.from_seq, to_seq=row.to_seq, messages=row.messages)

    def _advance_delivered_seq(
        self, conversation_uuid: uuid.UUID, recipient_user_id: str, up_to_seq: int
    ) -> None:
        self._session.execute(
            text(
                """
                UPDATE conversation_participants AS p
                SET delivered_seq = LEAST(GREATEST(p.delivered_seq, :up_to_seq), c.last_seq)
                FROM conversations AS c
                WHERE c.id = p.conversation_id
                  AND p.conversation_id = :conversation_id
                  AND p.user_id = :recipient
                  AND p.left_at IS NULL
                """
            ),
            {
                "conversation_id": conversation_uuid,
                "recipient": recipient_user_id,
                "up_to_seq": up_to_seq,
            },
        )


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None
