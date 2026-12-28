"""Repositorio PostgreSQL dos tickets da conexao em tempo real - SPEC-024.

O ticket e gravado so como hash (ADR-043, item 2), e o uso e atomico: um `UPDATE` que so
acerta o ticket ainda nao usado e dentro da validade, e devolve o que ele concede.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from chat_api.domain.realtime import IssuedTicket, TicketGrant
from chat_api.infrastructure.database.models import (
    ConversationParticipantModel,
    RealtimeTicketModel,
)


class PostgresRealtimeRepository:
    """Le e grava tickets e consulta destinatarios na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def save_ticket(
        self,
        ticket: IssuedTicket,
        user_id: str,
        session_id: str,
        can_contact_restricted: bool = False,
    ) -> None:
        self._session.execute(
            insert(RealtimeTicketModel).values(
                ticket_hash=ticket.ticket_hash,
                user_id=user_id,
                session_id=session_id,
                can_contact_restricted=can_contact_restricted,
                connection_expires_at=ticket.connection_expires_at,
                expires_at=ticket.expires_at,
            )
        )

    def use_ticket(self, ticket_hash: str) -> TicketGrant | None:
        row = self._session.execute(
            update(RealtimeTicketModel)
            .where(
                RealtimeTicketModel.ticket_hash == ticket_hash,
                RealtimeTicketModel.used_at.is_(None),
                RealtimeTicketModel.expires_at > func.now(),
            )
            .values(used_at=func.now())
            .returning(
                RealtimeTicketModel.user_id,
                RealtimeTicketModel.session_id,
                RealtimeTicketModel.connection_expires_at,
                RealtimeTicketModel.can_contact_restricted,
            )
            .execution_options(synchronize_session=False)
        ).first()
        if row is None:
            return None
        return TicketGrant(
            user_id=row.user_id,
            session_id=row.session_id,
            connection_expires_at=row.connection_expires_at,
            can_contact_restricted=row.can_contact_restricted,
        )

    def current_participants_among(
        self, conversation_id: str, user_ids: Sequence[str]
    ) -> set[str]:
        if not user_ids:
            return set()
        try:
            parsed = uuid.UUID(conversation_id)
        except (ValueError, AttributeError, TypeError):
            return set()
        return set(
            self._session.execute(
                select(ConversationParticipantModel.user_id).where(
                    ConversationParticipantModel.conversation_id == parsed,
                    ConversationParticipantModel.left_at.is_(None),
                    ConversationParticipantModel.user_id.in_(list(user_ids)),
                )
            ).scalars()
        )

    def delete_expired_tickets(self) -> int:
        result = self._session.execute(
            delete(RealtimeTicketModel)
            .where(RealtimeTicketModel.expires_at <= func.now())
            .execution_options(synchronize_session=False)
        )
        return int(result.rowcount or 0)

    def current_participants_joined_by(
        self, conversation_id: str, user_ids: Sequence[str], sent_at: datetime
    ) -> set[str]:
        """Destinatarios do `message.updated` (SPEC-031, R6): periodo vigente e
        `joined_at <= created_at` da mensagem, o mesmo corte da listagem."""

        if not user_ids:
            return set()
        try:
            parsed = uuid.UUID(conversation_id)
        except (ValueError, AttributeError, TypeError):
            return set()
        return set(
            self._session.execute(
                select(ConversationParticipantModel.user_id).where(
                    ConversationParticipantModel.conversation_id == parsed,
                    ConversationParticipantModel.left_at.is_(None),
                    ConversationParticipantModel.joined_at <= sent_at,
                    ConversationParticipantModel.user_id.in_(list(user_ids)),
                )
            ).scalars()
        )
