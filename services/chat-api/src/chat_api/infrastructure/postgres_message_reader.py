"""A mensagem que a pessoa pode ler (SPEC-034, T009; pesquisa da SPEC-034, R8).

Fica fora do repositorio de mensagens, que a SPEC-031 muda, para o merge das duas specs
ser so de juntar linhas. A SPEC-026 troca esta regra pela leitura dos periodos dela no
merge; ate la vale o filtro da SPEC-024: a mensagem da conversa gravada desde a entrada
do periodo vigente da pessoa (DEC-017 q3).
"""

from __future__ import annotations

import uuid

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from chat_api.domain.message import Message, MessageKind
from chat_api.infrastructure.database.models import (
    ConversationParticipantModel,
    MessageModel,
)


class PostgresMessageReader:
    """Le a mensagem na sessao recebida, so se a pessoa a le."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def readable_message(
        self, conversation_id: str, message_id: str, user_id: str
    ) -> Message | None:
        conversation_uuid = _parse_uuid(conversation_id)
        message_uuid = _parse_uuid(message_id)
        if conversation_uuid is None or message_uuid is None:
            return None
        model = self._session.execute(
            select(MessageModel)
            .join(
                ConversationParticipantModel,
                and_(
                    ConversationParticipantModel.conversation_id == MessageModel.conversation_id,
                    ConversationParticipantModel.user_id == user_id,
                    # So o periodo vigente: `left_at` nulo, nunca comparado com `=`.
                    ConversationParticipantModel.left_at.is_(None),
                ),
            )
            .where(
                MessageModel.id == message_uuid,
                MessageModel.conversation_id == conversation_uuid,
                MessageModel.created_at >= ConversationParticipantModel.joined_at,
                # A excluida (SPEC-031) responde como inexistente (D-034-4, ADR-019).
                MessageModel.deleted_at.is_(None),
            )
        ).scalar_one_or_none()
        if model is None:
            return None
        return Message(
            id=str(model.id),
            conversation_id=str(model.conversation_id),
            seq=int(model.seq),
            author_user_id=model.author_user_id,
            client_message_id=str(model.client_message_id),
            body=model.body,
            created_at=model.created_at,
            kind=MessageKind(model.kind),
            edited_at=model.edited_at,
        )


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except ValueError:
        return None
