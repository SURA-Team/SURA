"""Repositorio PostgreSQL das marcacoes pessoais - SPEC-034.

Favoritas (`favorite_messages`), categorias (`message_categories`) e marcacoes de
categoria (`message_category_marks`), sempre de uma pessoa so: toda consulta filtra pelo
dono, e nenhuma devolve marcacao de outra pessoa (SC-002).

- Favoritas (T043): favoritar de novo nao muda nada (`ON CONFLICT DO NOTHING`), e a lista
  vem da mensagem mais recente para a mais antiga (`messages.created_at`, desempate pelo
  `messages.id`), por cursor `(created_at, id)` do ultimo item visto (pesquisa R10). A
  lista nao refaz a conferencia de leitura (pesquisa R8): a favorita feita continua,
  inclusive a de uma conversa de que a pessoa saiu.
- `marks_for` (o `MarksReader`): as marcacoes da pessoa nos ids de uma pagina, numa
  consulta por tabela, para o `viewerMarks` (pesquisa R7).

O cadastro das categorias e as marcacoes de categoria entram com a historia 3.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import SavedMessagePageRecord
from chat_api.domain.message import Message
from chat_api.domain.saved_messages import CategoryRef, ViewerMarks
from chat_api.infrastructure.database.models import (
    FavoriteMessageModel,
    MessageCategoryMarkModel,
    MessageCategoryModel,
    MessageModel,
)


class PostgresSavedMessageRepository:
    """Le e grava as marcacoes pessoais na sessao recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    # Favoritas (historia 2)

    def add_favorite(self, user_id: str, message: Message) -> None:
        self._session.execute(
            insert(FavoriteMessageModel)
            .values(
                user_id=user_id,
                message_id=uuid.UUID(message.id),
                conversation_id=uuid.UUID(message.conversation_id),
                created_at=func.now(),
            )
            .on_conflict_do_nothing(
                index_elements=[FavoriteMessageModel.user_id, FavoriteMessageModel.message_id]
            )
        )

    def remove_favorite(self, user_id: str, message_id: str) -> None:
        message_uuid = _parse_uuid(message_id)
        if message_uuid is None:
            return
        self._session.execute(
            delete(FavoriteMessageModel).where(
                FavoriteMessageModel.user_id == user_id,
                FavoriteMessageModel.message_id == message_uuid,
            )
        )

    def list_favorites(
        self, user_id: str, after: tuple[datetime, str] | None, limit: int
    ) -> SavedMessagePageRecord:
        statement = select(MessageModel).join(
            FavoriteMessageModel,
            and_(
                FavoriteMessageModel.message_id == MessageModel.id,
                FavoriteMessageModel.user_id == user_id,
            ),
        )
        if after is not None:
            after_at, after_id = after
            after_uuid = uuid.UUID(after_id)
            # Depois do ultimo item visto na ordem decrescente `(created_at, id)`.
            statement = statement.where(
                or_(
                    MessageModel.created_at < after_at,
                    and_(MessageModel.created_at == after_at, MessageModel.id < after_uuid),
                )
            )
        models = (
            self._session.execute(
                statement.order_by(MessageModel.created_at.desc(), MessageModel.id.desc()).limit(
                    limit + 1
                )
            )
            .scalars()
            .all()
        )
        return SavedMessagePageRecord(
            items=tuple(_to_message(model) for model in models[:limit]),
            has_more=len(models) > limit,
        )

    def count_favorites(self, user_id: str) -> int:
        return int(
            self._session.execute(
                select(func.count())
                .select_from(FavoriteMessageModel)
                .where(FavoriteMessageModel.user_id == user_id)
            ).scalar_one()
        )

    # Marcacoes de uma pagina (`MarksReader`)

    def marks_for(self, user_id: str, message_ids: Sequence[str]) -> dict[str, ViewerMarks]:
        uuids = [
            parsed
            for parsed in (_parse_uuid(value) for value in dict.fromkeys(message_ids))
            if parsed is not None
        ]
        if not uuids:
            return {}
        favorites = {
            str(value)
            for value in self._session.execute(
                select(FavoriteMessageModel.message_id).where(
                    FavoriteMessageModel.user_id == user_id,
                    FavoriteMessageModel.message_id.in_(uuids),
                )
            ).scalars()
        }
        categories: dict[str, list[CategoryRef]] = {}
        rows = self._session.execute(
            select(
                MessageCategoryMarkModel.message_id,
                MessageCategoryModel.id,
                MessageCategoryModel.name,
            )
            .join(
                MessageCategoryModel,
                MessageCategoryModel.id == MessageCategoryMarkModel.category_id,
            )
            .where(
                MessageCategoryMarkModel.owner_user_id == user_id,
                # O dono da categoria tambem, como defesa: a marcacao e copia dele.
                MessageCategoryModel.owner_user_id == user_id,
                MessageCategoryMarkModel.message_id.in_(uuids),
            )
            # Da categoria mais antiga para a mais nova, como a lista de categorias.
            .order_by(MessageCategoryModel.created_at, MessageCategoryModel.id)
        ).all()
        for message_id, category_id, name in rows:
            categories.setdefault(str(message_id), []).append(CategoryRef(str(category_id), name))
        return {
            message_id: ViewerMarks(
                favorite=message_id in favorites,
                categories=tuple(categories.get(message_id, ())),
            )
            for message_id in favorites | categories.keys()
        }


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


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None
