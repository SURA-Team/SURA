"""Repositorio PostgreSQL das previas de link (`link_previews`) - SPEC-032, T056.

Modelo de dados da SPEC-032; pesquisa R5, R8, R9 e R13.

- A ligacao ao envio e o `UPDATE` condicional do modelo de dados, na transacao da
  mensagem: uma segunda transacao com o mesmo `id` espera a trava da linha e, ao reler a
  condicao, ja encontra `message_id` preenchido, entao nao liga nada.
- Quem ve a imagem: a previa pendente (`message_id` nulo), so quem pediu; a da mensagem,
  o participante com periodo vigente que entrou ate o envio dela (DEC-017 q3), e so com a
  mensagem nao excluida (`deleted_at` nulo; SPEC-031, pesquisa R10).
- A edicao que tira a previa (N12) devolve a linha a limpeza: `message_id` nulo e
  `expires_at` vencido.
- As comparacoes com nulo sao sempre `IS NULL` e `IS NOT NULL`, nunca `= NULL`.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, insert, select, text, update
from sqlalchemy.orm import Session

from chat_api.application.ports.link_preview import LinkPreviewImageSource
from chat_api.domain.link_preview import (
    AttachedLinkPreview,
    LinkPreview,
    LinkPreviewStatus,
)
from chat_api.infrastructure.database.models import (
    LinkPreviewImageFetchModel,
    LinkPreviewModel,
)


class PostgresLinkPreviewRepository:
    """Le e grava as previas de link na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, preview: LinkPreview) -> None:
        self._session.execute(
            insert(LinkPreviewModel).values(
                id=uuid.UUID(preview.id),
                requested_by_user_id=preview.requested_by_user_id,
                url=preview.url,
                status=preview.status.value,
                title=preview.title,
                description=preview.description,
                site_name=preview.site_name,
                image_source_url=preview.image_source_url,
                created_at=preview.created_at,
                expires_at=preview.expires_at,
                message_id=_parse_uuid(preview.message_id) if preview.message_id else None,
            )
        )

    def lock_requester(self, user_id: str) -> None:
        self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"chat_link_preview_requester:{user_id}"},
        )

    def add_image_fetch(self, *, id: str, user_id: str, fetched_at: datetime) -> None:
        self._session.execute(
            insert(LinkPreviewImageFetchModel).values(
                id=uuid.UUID(id), requested_by_user_id=user_id, fetched_at=fetched_at
            )
        )

    def count_image_fetches_since(self, user_id: str, since: datetime) -> int:
        return int(
            self._session.execute(
                select(func.count())
                .select_from(LinkPreviewImageFetchModel)
                .where(
                    LinkPreviewImageFetchModel.requested_by_user_id == user_id,
                    LinkPreviewImageFetchModel.fetched_at >= since,
                )
            ).scalar_one()
        )

    def mark_ready(self, preview: LinkPreview) -> None:
        self._session.execute(
            update(LinkPreviewModel)
            .where(
                LinkPreviewModel.id == uuid.UUID(preview.id),
                LinkPreviewModel.status == LinkPreviewStatus.UNAVAILABLE.value,
                LinkPreviewModel.message_id.is_(None),
            )
            .values(
                status=preview.status.value,
                title=preview.title,
                description=preview.description,
                site_name=preview.site_name,
                image_source_url=preview.image_source_url,
            )
            .execution_options(synchronize_session=False)
        )

    def count_requested_since(self, user_id: str, since: datetime) -> int:
        return int(
            self._session.execute(
                select(func.count())
                .select_from(LinkPreviewModel)
                .where(
                    LinkPreviewModel.requested_by_user_id == user_id,
                    LinkPreviewModel.created_at >= since,
                )
            ).scalar_one()
        )

    def attach_to_message(
        self,
        *,
        link_preview_id: str,
        message_id: str,
        author_user_id: str,
        message_first_link: str | None,
        now: datetime,
    ) -> AttachedLinkPreview | None:
        preview_uuid = _parse_uuid(link_preview_id)
        message_uuid = _parse_uuid(message_id)
        # Sem link no texto, nenhuma previa confere (pesquisa, R9).
        if preview_uuid is None or message_uuid is None or message_first_link is None:
            return None
        row = self._session.execute(
            update(LinkPreviewModel)
            .where(
                LinkPreviewModel.id == preview_uuid,
                LinkPreviewModel.requested_by_user_id == author_user_id,
                LinkPreviewModel.status == LinkPreviewStatus.READY.value,
                LinkPreviewModel.message_id.is_(None),
                LinkPreviewModel.expires_at > now,
                LinkPreviewModel.url == message_first_link,
            )
            .values(message_id=message_uuid)
            .returning(
                LinkPreviewModel.id,
                LinkPreviewModel.url,
                LinkPreviewModel.title,
                LinkPreviewModel.description,
                LinkPreviewModel.site_name,
                LinkPreviewModel.image_source_url,
            )
            .execution_options(synchronize_session=False)
        ).first()
        return _attached(row) if row is not None else None

    def detach_from_message(self, message_id: str, *, now: datetime) -> None:
        message_uuid = _parse_uuid(message_id)
        if message_uuid is None:
            return
        self._session.execute(
            update(LinkPreviewModel)
            .where(LinkPreviewModel.message_id == message_uuid)
            .values(message_id=None, expires_at=now)
            .execution_options(synchronize_session=False)
        )

    def for_messages(self, message_ids: Sequence[str]) -> dict[str, AttachedLinkPreview]:
        parsed = [value for value in (_parse_uuid(m) for m in message_ids) if value is not None]
        if not parsed:
            return {}
        rows = self._session.execute(
            select(
                LinkPreviewModel.message_id,
                LinkPreviewModel.id,
                LinkPreviewModel.url,
                LinkPreviewModel.title,
                LinkPreviewModel.description,
                LinkPreviewModel.site_name,
                LinkPreviewModel.image_source_url,
            ).where(
                LinkPreviewModel.message_id.is_not(None),
                LinkPreviewModel.message_id.in_(parsed),
            )
        ).all()
        return {str(row.message_id): _attached(row) for row in rows}

    def image_source_for(
        self, link_preview_id: str, user_id: str, now: datetime
    ) -> LinkPreviewImageSource | None:
        parsed = _parse_uuid(link_preview_id)
        if parsed is None:
            return None
        row = self._session.execute(
            text(
                """
                SELECT lp.id, lp.image_source_url
                FROM link_previews AS lp
                LEFT JOIN messages AS m ON m.id = lp.message_id
                WHERE lp.id = :id
                  AND lp.status = 'ready'
                  AND lp.image_source_url IS NOT NULL
                  AND (
                      (
                          lp.message_id IS NULL
                          AND lp.requested_by_user_id = :user_id
                          AND lp.expires_at > :now
                      )
                      OR (
                          lp.message_id IS NOT NULL
                          AND m.id IS NOT NULL
                          AND m.deleted_at IS NULL
                          AND EXISTS (
                              SELECT 1 FROM conversation_participants AS p
                              WHERE p.conversation_id = m.conversation_id
                                AND p.user_id = :user_id
                                AND p.left_at IS NULL
                                AND p.joined_at <= m.created_at
                          )
                      )
                  )
                """
            ),
            {"id": parsed, "user_id": user_id, "now": now},
        ).first()
        if row is None:
            return None
        return LinkPreviewImageSource(
            link_preview_id=str(row.id), image_source_url=row.image_source_url
        )

    def delete_expired_unattached(self, now: datetime) -> int:
        result = self._session.execute(
            delete(LinkPreviewModel)
            .where(
                LinkPreviewModel.message_id.is_(None),
                LinkPreviewModel.expires_at < now,
            )
            .execution_options(synchronize_session=False)
        )
        return int(result.rowcount or 0)

    def delete_image_fetches_before(self, before: datetime) -> int:
        result = self._session.execute(
            delete(LinkPreviewImageFetchModel)
            .where(LinkPreviewImageFetchModel.fetched_at < before)
            .execution_options(synchronize_session=False)
        )
        return int(result.rowcount or 0)


def _attached(row: object) -> AttachedLinkPreview:
    return AttachedLinkPreview(
        id=str(row.id),  # type: ignore[attr-defined]
        url=row.url,  # type: ignore[attr-defined]
        title=row.title,  # type: ignore[attr-defined]
        description=row.description,  # type: ignore[attr-defined]
        site_name=row.site_name,  # type: ignore[attr-defined]
        has_image=row.image_source_url is not None,  # type: ignore[attr-defined]
    )


def _parse_uuid(value: str | None) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        return None
