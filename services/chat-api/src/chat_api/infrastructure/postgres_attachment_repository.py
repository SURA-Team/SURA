"""Repositorio PostgreSQL dos anexos (`message_attachments`) e dos desvinculos pendentes
(`pending_file_unlinks`) - SPEC-029, data-model.md.

- Gravacao: na transacao da mensagem, depois do `INSERT` dela (R2, passo 5).
- Verificacao (R4): o lote dos `verifying` mais antigos, pelo indice parcial, com
  `FOR UPDATE SKIP LOCKED` so nas linhas dos anexos; a mudanca de estado e condicional
  (`WHERE status = 'verifying'`), entao a leitura e a rotina nao se sobrepoem.
- Desvinculos (R6): a linha nasce na transacao do expurgo ou da compensacao do envio e
  sai quando o `unlinkFile` responde; cada tentativa que falha soma em `attempts`.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, delete, func, literal, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import (
    PendingUnlink,
    VerifyingAttachment,
)
from chat_api.domain.attachment import (
    Attachment,
    AttachmentStatus,
    AttachmentType,
    NewAttachment,
)
from chat_api.infrastructure.database.models import (
    MessageAttachmentModel,
    MessageModel,
    PendingFileUnlinkModel,
)


class PostgresAttachmentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(
        self, message_id: str, attachments: Sequence[NewAttachment]
    ) -> tuple[Attachment, ...]:
        if not attachments:
            return ()
        message_uuid = uuid.UUID(message_id)
        rows = self._session.execute(
            insert(MessageAttachmentModel)
            .values(
                [
                    {
                        "id": uuid.UUID(item.id),
                        "message_id": message_uuid,
                        "position": item.position,
                        "file_id": item.file_id,
                        "type": item.type.value,
                        "content_type": item.content_type,
                        "size_bytes": item.size_bytes,
                        "name": item.name,
                        "duration_seconds": item.duration_seconds,
                        "status": item.status.value,
                    }
                    for item in attachments
                ]
            )
            .returning(
                MessageAttachmentModel.id, MessageAttachmentModel.status_changed_at
            )
        ).all()
        changed_at = {str(row_id): at for row_id, at in rows}
        return tuple(
            Attachment(
                id=item.id,
                file_id=item.file_id,
                position=item.position,
                type=item.type,
                content_type=item.content_type,
                size_bytes=item.size_bytes,
                status=item.status,
                name=item.name,
                duration_seconds=item.duration_seconds,
                status_changed_at=changed_at.get(item.id),
            )
            for item in attachments
        )

    def now(self) -> datetime:
        return self._session.execute(select(func.now())).scalar_one()

    def lock_verifying_batch(
        self, limit: int, after: tuple[datetime, str] | None = None
    ) -> list[VerifyingAttachment]:
        query = (
            select(
                MessageAttachmentModel.id,
                MessageAttachmentModel.message_id,
                MessageModel.conversation_id,
                MessageAttachmentModel.file_id,
                MessageAttachmentModel.type,
                MessageAttachmentModel.status_changed_at,
            )
            .join(MessageModel, MessageModel.id == MessageAttachmentModel.message_id)
            .where(MessageAttachmentModel.status == AttachmentStatus.VERIFYING.value)
        )
        if after is not None:
            # Pagina por `(status_changed_at, id)`: o que continua em verificacao nao
            # volta na mesma execucao.
            query = query.where(
                tuple_(
                    MessageAttachmentModel.status_changed_at, MessageAttachmentModel.id
                )
                > tuple_(literal(after[0]), literal(uuid.UUID(after[1])))
            )
        rows = self._session.execute(
            query.order_by(
                MessageAttachmentModel.status_changed_at.asc(),
                MessageAttachmentModel.id.asc(),
            )
            .limit(limit)
            .with_for_update(skip_locked=True, of=MessageAttachmentModel)
        ).all()
        return [
            VerifyingAttachment(
                id=str(row_id),
                message_id=str(message_id),
                conversation_id=str(conversation_id),
                file_id=file_id,
                type=AttachmentType(kind),
                status_changed_at=changed_at,
            )
            for row_id, message_id, conversation_id, file_id, kind, changed_at in rows
        ]

    def finish_verification(
        self,
        attachment_id: str,
        status: AttachmentStatus,
        *,
        content_type: str | None = None,
        size_bytes: int | None = None,
    ) -> bool:
        """Grava o estado final do anexo ainda `verifying`; `False` se ja tinha mudado.

        Na liberacao, o tipo e o tamanho podem mudar (a HEIC vira JPEG na verificacao do
        Servico de Arquivos, ADR-023): quem chama passa os do resumo novo.
        """

        parsed = _parse_uuid(attachment_id)
        if parsed is None or status is AttachmentStatus.VERIFYING:
            return False
        values: dict[str, object] = {
            "status": status.value,
            "status_changed_at": func.now(),
        }
        if content_type is not None:
            values["content_type"] = content_type
        if size_bytes is not None:
            values["size_bytes"] = size_bytes
        result = self._session.execute(
            update(MessageAttachmentModel)
            .where(
                MessageAttachmentModel.id == parsed,
                MessageAttachmentModel.status == AttachmentStatus.VERIFYING.value,
            )
            .values(**values)
            .execution_options(synchronize_session=False)
        )
        return bool(result.rowcount)

    # --- Desvinculos pendentes (R6) -------------------------------------------------

    def queue_unlinks(self, items: Sequence[PendingUnlink]) -> None:
        if not items:
            return
        self._session.execute(
            insert(PendingFileUnlinkModel)
            .values(
                [
                    {"file_id": item.file_id, "message_id": uuid.UUID(item.message_id)}
                    for item in items
                ]
            )
            .on_conflict_do_nothing(index_elements=["file_id", "message_id"])
        )

    def queue_unlinks_for_messages(self, message_ids: Sequence[str]) -> int:
        """Copia os vinculos dos anexos das mensagens para `pending_file_unlinks`, na
        transacao do expurgo, antes do `DELETE` (data-model.md, "Expurgo")."""

        parsed = [
            item for item in (_parse_uuid(value) for value in message_ids) if item
        ]
        if not parsed:
            return 0
        result = self._session.execute(
            insert(PendingFileUnlinkModel)
            .from_select(
                ["file_id", "message_id"],
                select(
                    MessageAttachmentModel.file_id, MessageAttachmentModel.message_id
                ).where(MessageAttachmentModel.message_id.in_(parsed)),
            )
            .on_conflict_do_nothing(index_elements=["file_id", "message_id"])
        )
        return int(result.rowcount or 0)

    def pending_unlinks(self, limit: int) -> list[PendingUnlink]:
        rows = self._session.execute(
            select(PendingFileUnlinkModel.file_id, PendingFileUnlinkModel.message_id)
            .order_by(
                PendingFileUnlinkModel.attempts.asc(),
                PendingFileUnlinkModel.created_at.asc(),
            )
            .limit(limit)
        ).all()
        return [PendingUnlink(file_id, str(message_id)) for file_id, message_id in rows]

    def remove_pending_unlink(self, item: PendingUnlink) -> None:
        self._session.execute(delete(PendingFileUnlinkModel).where(_pending_key(item)))

    def record_unlink_failure(self, item: PendingUnlink) -> None:
        self._session.execute(
            update(PendingFileUnlinkModel)
            .where(_pending_key(item))
            .values(
                attempts=PendingFileUnlinkModel.attempts + 1, last_attempt_at=func.now()
            )
            .execution_options(synchronize_session=False)
        )


def attachments_of(model: MessageModel) -> tuple[Attachment, ...]:
    """Os anexos da mensagem lida, ja carregados pela relacao `selectin`."""

    return tuple(attachment_of(item) for item in model.attachments)


def attachment_of(model: MessageAttachmentModel) -> Attachment:
    return Attachment(
        id=str(model.id),
        file_id=model.file_id,
        position=int(model.position),
        type=AttachmentType(model.type),
        content_type=model.content_type,
        size_bytes=int(model.size_bytes),
        status=AttachmentStatus(model.status),
        name=model.name,
        duration_seconds=model.duration_seconds,
        status_changed_at=model.status_changed_at,
    )


def _pending_key(item: PendingUnlink):  # type: ignore[no-untyped-def]
    return and_(
        PendingFileUnlinkModel.file_id == item.file_id,
        PendingFileUnlinkModel.message_id == uuid.UUID(item.message_id),
    )


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None
