"""Repositorio PostgreSQL das mensagens (`messages`) - SPEC-024.

- Ordem: a gravacao trava a linha da conversa com `UPDATE conversations SET last_seq =
  last_seq + 1 ... RETURNING`, e a data e hora e o `clock_timestamp()` lido depois da
  trava. Envios na mesma conversa sao serializados; conversas diferentes nao disputam a
  trava (pesquisa R3).
- Uma gravacao por mensagem: o indice unico `(author_user_id, client_message_id)`. A
  mensagem ja gravada e procurada antes; se outra transacao gravar a mesma no meio do
  caminho, a violacao do indice desfaz so o ponto de salvamento, inclusive o `last_seq`
  avancado, e a gravada e devolvida (pesquisa R4).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, insert, select, text, tuple_, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import (
    ConversationMessageFacts,
    MessagePage,
)
from chat_api.domain.message import Message
from chat_api.infrastructure.database.models import ConversationModel, MessageModel

CLIENT_ID_UNIQUE_INDEX = "uq_messages_author_client_id"


class PostgresMessageRepository:
    """Le e grava mensagens na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find_by_client_id(self, author_user_id: str, client_message_id: str) -> Message | None:
        client_uuid = _parse_uuid(client_message_id)
        if client_uuid is None:
            return None
        model = self._session.execute(
            select(MessageModel).where(
                MessageModel.author_user_id == author_user_id,
                MessageModel.client_message_id == client_uuid,
            )
        ).scalar_one_or_none()
        return _to_message(model) if model is not None else None

    def append(
        self,
        conversation_id: str,
        author_user_id: str,
        client_message_id: str,
        body: str,
    ) -> tuple[Message, bool]:
        existing = self.find_by_client_id(author_user_id, client_message_id)
        if existing is not None:
            return existing, False

        conversation_uuid = uuid.UUID(conversation_id)
        message_id = uuid.uuid4()
        try:
            with self._session.begin_nested():
                seq = self._session.execute(
                    update(ConversationModel)
                    .where(ConversationModel.id == conversation_uuid)
                    .values(last_seq=ConversationModel.last_seq + 1)
                    .returning(ConversationModel.last_seq)
                    .execution_options(synchronize_session=False)
                ).scalar_one()
                created_at = self._session.execute(
                    insert(MessageModel)
                    .values(
                        id=message_id,
                        conversation_id=conversation_uuid,
                        seq=seq,
                        author_user_id=author_user_id,
                        client_message_id=uuid.UUID(client_message_id),
                        body=body,
                        # Lida depois da trava: a data e hora acompanha o `seq` (R3).
                        created_at=func.clock_timestamp(),
                    )
                    .returning(MessageModel.created_at)
                ).scalar_one()
                self._session.execute(
                    update(ConversationModel)
                    .where(ConversationModel.id == conversation_uuid)
                    .values(last_message_at=created_at, last_activity_at=created_at)
                    .execution_options(synchronize_session=False)
                )
        except IntegrityError as exc:
            if _constraint_name(exc) != CLIENT_ID_UNIQUE_INDEX:
                raise
            # Outra transacao gravou a mesma mensagem primeiro (toque duplo, nova tentativa).
            existing = self.find_by_client_id(author_user_id, client_message_id)
            if existing is None:  # pragma: no cover - o indice unico garante a linha
                raise
            return existing, False

        return (
            Message(
                id=str(message_id),
                conversation_id=conversation_id,
                seq=int(seq),
                author_user_id=author_user_id,
                client_message_id=client_message_id,
                body=body,
                created_at=created_at,
            ),
            True,
        )

    def get(self, message_id: str) -> Message | None:
        parsed = _parse_uuid(message_id)
        if parsed is None:
            return None
        model = self._session.get(MessageModel, parsed)
        return _to_message(model) if model is not None else None

    def list_page(
        self,
        conversation_id: str,
        *,
        since: datetime,
        after_seq: int | None,
        limit: int,
    ) -> MessagePage:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return MessagePage(items=(), has_more=False)
        statement = select(MessageModel).where(
            MessageModel.conversation_id == parsed,
            # So as do periodo vigente: quem entra so ve dali em diante (DEC-017 q3).
            MessageModel.created_at >= since,
        )
        if after_seq is None:
            rows = list(
                self._session.execute(
                    statement.order_by(MessageModel.seq.desc()).limit(limit + 1)
                ).scalars()
            )
            page = list(reversed(rows[:limit]))
        else:
            rows = list(
                self._session.execute(
                    statement.where(MessageModel.seq > after_seq)
                    .order_by(MessageModel.seq.asc())
                    .limit(limit + 1)
                ).scalars()
            )
            page = rows[:limit]
        return MessagePage(
            items=tuple(_to_message(model) for model in page), has_more=len(rows) > limit
        )

    def facts_for(
        self, user_id: str, periods: Sequence[tuple[str, datetime, int]]
    ) -> dict[str, ConversationMessageFacts]:
        valid = [
            (parsed, joined_at, last_read_seq)
            for conversation_id, joined_at, last_read_seq in periods
            if (parsed := _parse_uuid(conversation_id)) is not None
        ]
        if not valid:
            return {}
        rows = self._session.execute(
            text(
                """
                SELECT v.conversation_id,
                       m.id, m.seq, m.author_user_id, m.client_message_id, m.body,
                       m.created_at,
                       EXISTS (
                           SELECT 1 FROM messages AS u
                           WHERE u.conversation_id = v.conversation_id
                             AND u.seq > v.last_read_seq
                             AND u.author_user_id <> :user_id
                       ) AS has_unread
                FROM unnest(
                    CAST(:conversation_ids AS uuid[]),
                    CAST(:joined_ats AS timestamptz[]),
                    CAST(:last_read_seqs AS bigint[])
                ) AS v(conversation_id, joined_at, last_read_seq)
                LEFT JOIN LATERAL (
                    SELECT * FROM messages AS l
                    WHERE l.conversation_id = v.conversation_id
                      AND l.created_at >= v.joined_at
                    ORDER BY l.seq DESC
                    LIMIT 1
                ) AS m ON TRUE
                """
            ),
            {
                "user_id": user_id,
                "conversation_ids": [item[0] for item in valid],
                "joined_ats": [item[1] for item in valid],
                "last_read_seqs": [item[2] for item in valid],
            },
        ).all()
        facts: dict[str, ConversationMessageFacts] = {}
        for row in rows:
            conversation_id = str(row.conversation_id)
            last_message = (
                Message(
                    id=str(row.id),
                    conversation_id=conversation_id,
                    seq=int(row.seq),
                    author_user_id=row.author_user_id,
                    client_message_id=str(row.client_message_id),
                    body=row.body,
                    created_at=row.created_at,
                )
                if row.id is not None
                else None
            )
            facts[conversation_id] = ConversationMessageFacts(
                last_message=last_message, has_unread=bool(row.has_unread)
            )
        return facts

    def advance_read(self, conversation_id: str, user_id: str, last_read_seq: int) -> None:
        parsed = _parse_uuid(conversation_id)
        if parsed is None:
            return
        # So avanca (o valor menor nao muda nada) e nunca passa do `last_seq` (R9).
        self._session.execute(
            text(
                """
                UPDATE conversation_participants AS p
                SET last_read_seq = LEAST(GREATEST(p.last_read_seq, :last_read_seq), c.last_seq)
                FROM conversations AS c
                WHERE c.id = p.conversation_id
                  AND p.conversation_id = :conversation_id
                  AND p.user_id = :user_id
                  AND p.left_at IS NULL
                """
            ),
            {"conversation_id": parsed, "user_id": user_id, "last_read_seq": last_read_seq},
        )

    def get_many_by_seq(
        self, keys: Sequence[tuple[str, int]]
    ) -> dict[tuple[str, int], Message]:
        parsed = [
            (conversation_uuid, seq)
            for conversation_uuid, seq in (
                (_parse_uuid(conversation_id), seq) for conversation_id, seq in keys
            )
            if conversation_uuid is not None
        ]
        if not parsed:
            return {}
        models = self._session.execute(
            select(MessageModel).where(
                tuple_(MessageModel.conversation_id, MessageModel.seq).in_(parsed)
            )
        ).scalars()
        return {(str(model.conversation_id), int(model.seq)): _to_message(model) for model in models}


def _constraint_name(exc: IntegrityError) -> str | None:
    diag = getattr(exc.orig, "diag", None)
    return getattr(diag, "constraint_name", None)


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None


def _to_message(model: MessageModel) -> Message:
    return Message(
        id=str(model.id),
        conversation_id=str(model.conversation_id),
        seq=int(model.seq),
        author_user_id=model.author_user_id,
        client_message_id=str(model.client_message_id),
        body=model.body,
        created_at=model.created_at,
    )
