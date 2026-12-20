"""Repositorio PostgreSQL das mensagens fixadas (`pinned_messages`) - SPEC-034, T025.

Fixada vigente: `expires_at` nulo ou depois de `now()`, o relogio do banco (pesquisa da
SPEC-034, R3). O teste com nulo e sempre `IS NULL`, nunca uma comparacao. As vencidas nao
aparecem em nenhuma leitura e so saem da tabela na proxima fixacao da conversa, sob a
trava dela; nao ha rotina de limpeza.

A gravacao usa uma so leitura de `clock_timestamp()` para `pinned_at` e `expires_at`, para
os dois baterem com o prazo (`pin_expires_at`).

A mensagem excluida (SPEC-031) nao aparece nas leituras (`deleted_at IS NULL`); a exclusao
ja apaga a fixacao na mesma transacao (T068).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import ColumnElement, and_, delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import PinnedMessageRecord
from chat_api.domain.message import Message, MessageKind
from chat_api.domain.saved_messages import PinDuration, pin_expires_at
from chat_api.infrastructure.database.models import (
    ConversationParticipantModel,
    MessageModel,
    PinnedMessageModel,
)
from chat_api.infrastructure.postgres_attachment_repository import attachments_of


def _is_current() -> ColumnElement[bool]:
    return or_(
        PinnedMessageModel.expires_at.is_(None),
        PinnedMessageModel.expires_at > func.now(),
    )


class PostgresPinnedMessageRepository:
    """Le e grava as fixadas na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_current(self, conversation_id: str) -> list[PinnedMessageRecord]:
        conversation_uuid = _parse_uuid(conversation_id)
        if conversation_uuid is None:
            return []
        rows = self._session.execute(
            select(PinnedMessageModel, MessageModel)
            .join(MessageModel, MessageModel.id == PinnedMessageModel.message_id)
            .where(
                PinnedMessageModel.conversation_id == conversation_uuid,
                _is_current(),
                MessageModel.deleted_at.is_(None),
            )
            .order_by(
                PinnedMessageModel.pinned_at.desc(), PinnedMessageModel.message_id
            )
            # A fixacao pode ter sido trocada nesta transacao por `save`, fora do ORM.
            .execution_options(populate_existing=True)
        ).all()
        return [_to_record(pin, message) for pin, message in rows]

    def get_current(
        self, conversation_id: str, message_id: str
    ) -> PinnedMessageRecord | None:
        conversation_uuid = _parse_uuid(conversation_id)
        message_uuid = _parse_uuid(message_id)
        if conversation_uuid is None or message_uuid is None:
            return None
        row = self._session.execute(
            select(PinnedMessageModel, MessageModel)
            .join(MessageModel, MessageModel.id == PinnedMessageModel.message_id)
            .where(
                PinnedMessageModel.conversation_id == conversation_uuid,
                PinnedMessageModel.message_id == message_uuid,
                _is_current(),
                MessageModel.deleted_at.is_(None),
            )
            .execution_options(populate_existing=True)
        ).first()
        return _to_record(row[0], row[1]) if row is not None else None

    def delete_expired(self, conversation_id: str) -> int:
        conversation_uuid = _parse_uuid(conversation_id)
        if conversation_uuid is None:
            return 0
        result = self._session.execute(
            delete(PinnedMessageModel).where(
                PinnedMessageModel.conversation_id == conversation_uuid,
                # So as que tem prazo: `always` (nulo) nunca vence.
                PinnedMessageModel.expires_at.is_not(None),
                PinnedMessageModel.expires_at <= func.now(),
            )
        )
        return int(result.rowcount or 0)

    def count_current(self, conversation_id: str) -> int:
        conversation_uuid = _parse_uuid(conversation_id)
        if conversation_uuid is None:
            return 0
        return int(
            self._session.execute(
                select(func.count())
                .select_from(PinnedMessageModel)
                .where(
                    PinnedMessageModel.conversation_id == conversation_uuid,
                    _is_current(),
                )
            ).scalar_one()
        )

    def save(
        self,
        conversation_id: str,
        message_id: str,
        pinned_by_user_id: str,
        duration: PinDuration,
    ) -> PinnedMessageRecord:
        pinned_at: datetime = self._session.execute(
            select(func.clock_timestamp())
        ).scalar_one()
        expires_at = pin_expires_at(duration, pinned_at)
        values = {
            "pinned_by_user_id": pinned_by_user_id,
            "duration": duration.value,
            "pinned_at": pinned_at,
            "expires_at": expires_at,
        }
        statement = insert(PinnedMessageModel).values(
            message_id=uuid.UUID(message_id),
            conversation_id=uuid.UUID(conversation_id),
            **values,
        )
        # Fixar de novo troca o tempo, contado de agora, sem ocupar outra vaga (N2).
        self._session.execute(
            statement.on_conflict_do_update(
                index_elements=[PinnedMessageModel.message_id], set_=values
            )
        )
        record = self.get_current(conversation_id, message_id)
        assert record is not None
        return record

    def delete(self, conversation_id: str, message_id: str) -> bool:
        """Apaga a linha; devolve True so se a fixacao ainda estava vigente."""

        conversation_uuid = _parse_uuid(conversation_id)
        message_uuid = _parse_uuid(message_id)
        if conversation_uuid is None or message_uuid is None:
            return False
        was_current = self._session.execute(
            delete(PinnedMessageModel)
            .where(
                PinnedMessageModel.conversation_id == conversation_uuid,
                PinnedMessageModel.message_id == message_uuid,
            )
            .returning(_is_current())
        ).scalar_one_or_none()
        return bool(was_current)

    def current_viewers_among(
        self, conversation_id: str, user_ids: Sequence[str]
    ) -> dict[str, datetime]:
        """Entre `user_ids`, quem participa hoje da conversa, com a entrada do periodo
        vigente, para filtrar as fixadas de cada destinatario (DEC-017 q3)."""

        conversation_uuid = _parse_uuid(conversation_id)
        if conversation_uuid is None or not user_ids:
            return {}
        rows = self._session.execute(
            select(
                ConversationParticipantModel.user_id,
                ConversationParticipantModel.joined_at,
            ).where(
                and_(
                    ConversationParticipantModel.conversation_id == conversation_uuid,
                    ConversationParticipantModel.user_id.in_(list(user_ids)),
                    ConversationParticipantModel.left_at.is_(None),
                )
            )
        ).all()
        return {user_id: joined_at for user_id, joined_at in rows}


def _to_record(pin: PinnedMessageModel, message: MessageModel) -> PinnedMessageRecord:
    return PinnedMessageRecord(
        message=Message(
            id=str(message.id),
            conversation_id=str(message.conversation_id),
            seq=int(message.seq),
            author_user_id=message.author_user_id,
            client_message_id=str(message.client_message_id),
            body=message.body,
            created_at=message.created_at,
            # A editada continua fixada, com o texto novo e `editedAt` (T069).
            kind=MessageKind(message.kind),
            edited_at=message.edited_at,
            # SPEC-030 (T061): a figurinha fixada ou salva continua com o id.
            sticker_id=message.sticker_id,
            # SPEC-029 (R7): a fixada com anexo continua com eles.
            attachments=attachments_of(message),
        ),
        duration=PinDuration(pin.duration),
        pinned_at=pin.pinned_at,
        expires_at=pin.expires_at,
        pinned_by_user_id=pin.pinned_by_user_id,
    )


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except ValueError:
        return None
