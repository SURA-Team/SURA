"""Repositorio PostgreSQL das marcacoes pessoais - SPEC-034.

Favoritas (`favorite_messages`), categorias (`message_categories`) e marcacoes de
categoria (`message_category_marks`), sempre de uma pessoa so: toda consulta filtra pelo
dono, e nenhuma devolve marcacao de outra pessoa (SC-002).

- Favoritas (T043): favoritar de novo nao muda nada (`ON CONFLICT DO NOTHING`), e a lista
  vem da mensagem mais recente para a mais antiga (`messages.created_at`, desempate pelo
  `messages.id`), por cursor `(created_at, id)` do ultimo item visto (pesquisa R10). A
  lista nao refaz a conferencia de leitura (pesquisa R8): a favorita feita continua,
  inclusive a de uma conversa de que a pessoa saiu.
- Categorias (T058): ate 20 por pessoa e nome repetido pela `name_key`, sob a trava da
  pessoa (`lock_owner`, `pg_advisory_xact_lock`), tomada pelo caso de uso antes de criar,
  renomear, excluir ou marcar; o indice unico `(owner_user_id, name_key)` e a ultima
  barreira. A lista vem da mais antiga para a mais nova, com a contagem de marcacoes de
  cada uma (pesquisa R10). A categoria de outra pessoa responde como inexistente.
- Marcacoes de categoria (T058): `set_message_categories` apaga as da pessoa na mensagem
  que nao estao no pedido e insere as que faltam, na mesma transacao; a lista da categoria
  segue a ordem e o cursor das favoritas.
- `marks_for` (o `MarksReader`): as marcacoes da pessoa nos ids de uma pagina, numa
  consulta por tabela, para o `viewerMarks` (pesquisa R7).
- Mensagem excluida (SPEC-031, T068): `delete_marks_for_message` apaga a favorita e as
  marcacoes de todos, na transacao da exclusao, e as listas filtram `deleted_at IS NULL`.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, and_, delete, func, or_, select, text, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.application.ports.repositories import (
    MessageCategoryRecord,
    SavedMessagePageRecord,
)
from chat_api.domain.message import Message, MessageKind
from chat_api.domain.saved_messages import CategoryRef, ViewerMarks
from chat_api.infrastructure.database.models import (
    FavoriteMessageModel,
    MessageCategoryMarkModel,
    MessageCategoryModel,
    MessageModel,
)
from chat_api.infrastructure.postgres_attachment_repository import attachments_of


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
                index_elements=[
                    FavoriteMessageModel.user_id,
                    FavoriteMessageModel.message_id,
                ]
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
        return self._message_page(statement, after, limit)

    def count_favorites(self, user_id: str) -> int:
        return int(
            self._session.execute(
                select(func.count())
                .select_from(FavoriteMessageModel)
                .where(FavoriteMessageModel.user_id == user_id)
            ).scalar_one()
        )

    # Categorias e marcacoes de categoria (historia 3)

    def lock_owner(self, user_id: str) -> None:
        """Serializa, ate o fim da transacao, as mudancas de categoria da pessoa."""

        self._session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"chat_message_categories:{user_id}"},
        )

    def list_categories(self, user_id: str) -> list[MessageCategoryRecord]:
        rows = self._session.execute(
            self._categories_with_count(user_id).order_by(
                MessageCategoryModel.created_at, MessageCategoryModel.id
            )
        ).all()
        return [_to_category(model, count) for model, count in rows]

    def get_category(
        self, user_id: str, category_id: str
    ) -> MessageCategoryRecord | None:
        category_uuid = _parse_uuid(category_id)
        if category_uuid is None:
            return None
        row = self._session.execute(
            self._categories_with_count(user_id).where(
                MessageCategoryModel.id == category_uuid
            )
        ).first()
        return _to_category(row[0], row[1]) if row is not None else None

    def count_categories(self, user_id: str) -> int:
        return int(
            self._session.execute(
                select(func.count())
                .select_from(MessageCategoryModel)
                .where(MessageCategoryModel.owner_user_id == user_id)
            ).scalar_one()
        )

    def create_category(
        self, user_id: str, name: str, name_key: str
    ) -> MessageCategoryRecord | None:
        row = self._session.execute(
            insert(MessageCategoryModel)
            .values(
                id=uuid.uuid4(),
                owner_user_id=user_id,
                name=name,
                name_key=name_key,
                created_at=func.now(),
                updated_at=func.now(),
            )
            .on_conflict_do_nothing(
                index_elements=[
                    MessageCategoryModel.owner_user_id,
                    MessageCategoryModel.name_key,
                ]
            )
            .returning(
                MessageCategoryModel.id,
                MessageCategoryModel.name,
                MessageCategoryModel.created_at,
            )
        ).first()
        if row is None:
            return None
        return MessageCategoryRecord(
            id=str(row.id), name=row.name, messages_count=0, created_at=row.created_at
        )

    def rename_category(
        self, user_id: str, category_id: str, name: str, name_key: str
    ) -> bool:
        category_uuid = uuid.UUID(category_id)
        taken = self._session.execute(
            select(MessageCategoryModel.id).where(
                MessageCategoryModel.owner_user_id == user_id,
                MessageCategoryModel.name_key == name_key,
                MessageCategoryModel.id != category_uuid,
            )
        ).first()
        if taken is not None:
            return False
        # O mesmo nome, ou so outra caixa, e aceito: a chave e a da propria categoria.
        self._session.execute(
            update(MessageCategoryModel)
            .where(
                MessageCategoryModel.owner_user_id == user_id,
                MessageCategoryModel.id == category_uuid,
            )
            .values(name=name, name_key=name_key, updated_at=func.now())
        )
        return True

    def delete_category(self, user_id: str, category_id: str) -> bool:
        category_uuid = _parse_uuid(category_id)
        if category_uuid is None:
            return False
        # As marcacoes saem pela chave estrangeira com `ON DELETE CASCADE` (cenario 3.4).
        deleted = self._session.execute(
            delete(MessageCategoryModel)
            .where(
                MessageCategoryModel.owner_user_id == user_id,
                MessageCategoryModel.id == category_uuid,
            )
            .returning(MessageCategoryModel.id)
        ).first()
        return deleted is not None

    def owned_category_ids(self, user_id: str, category_ids: Sequence[str]) -> set[str]:
        uuids = _parse_uuids(category_ids)
        if not uuids:
            return set()
        return {
            str(value)
            for value in self._session.execute(
                select(MessageCategoryModel.id).where(
                    MessageCategoryModel.owner_user_id == user_id,
                    MessageCategoryModel.id.in_(uuids),
                )
            ).scalars()
        }

    def set_message_categories(
        self, user_id: str, message: Message, category_ids: Sequence[str]
    ) -> None:
        message_uuid = uuid.UUID(message.id)
        wanted = _parse_uuids(category_ids)
        stale = delete(MessageCategoryMarkModel).where(
            MessageCategoryMarkModel.owner_user_id == user_id,
            MessageCategoryMarkModel.message_id == message_uuid,
        )
        if wanted:
            stale = stale.where(MessageCategoryMarkModel.category_id.not_in(wanted))
        self._session.execute(stale)
        if not wanted:
            return
        self._session.execute(
            insert(MessageCategoryMarkModel)
            .values(
                [
                    {
                        "category_id": category_uuid,
                        "message_id": message_uuid,
                        "owner_user_id": user_id,
                        "conversation_id": uuid.UUID(message.conversation_id),
                        "created_at": func.now(),
                    }
                    for category_uuid in wanted
                ]
            )
            .on_conflict_do_nothing(
                index_elements=[
                    MessageCategoryMarkModel.category_id,
                    MessageCategoryMarkModel.message_id,
                ]
            )
        )

    def list_category_messages(
        self,
        user_id: str,
        category_id: str,
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> SavedMessagePageRecord:
        statement = select(MessageModel).join(
            MessageCategoryMarkModel,
            and_(
                MessageCategoryMarkModel.message_id == MessageModel.id,
                MessageCategoryMarkModel.owner_user_id == user_id,
                MessageCategoryMarkModel.category_id == uuid.UUID(category_id),
            ),
        )
        return self._message_page(statement, after, limit)

    def count_category_messages(self, user_id: str, category_id: str) -> int:
        return int(
            self._session.execute(
                select(func.count())
                .select_from(MessageCategoryMarkModel)
                .where(
                    MessageCategoryMarkModel.owner_user_id == user_id,
                    MessageCategoryMarkModel.category_id == uuid.UUID(category_id),
                )
            ).scalar_one()
        )

    def _categories_with_count(self, user_id: str) -> Select:
        """As categorias da pessoa, cada uma com quantas mensagens marca."""

        marks = (
            select(func.count())
            .select_from(MessageCategoryMarkModel)
            .where(
                MessageCategoryMarkModel.category_id == MessageCategoryModel.id,
                MessageCategoryMarkModel.owner_user_id == user_id,
            )
            .scalar_subquery()
        )
        return select(MessageCategoryModel, marks).where(
            MessageCategoryModel.owner_user_id == user_id
        )

    def _message_page(
        self, statement: Select, after: tuple[datetime, str] | None, limit: int
    ) -> SavedMessagePageRecord:
        """Pagina de mensagens salvas, da mais recente para a mais antiga (pesquisa R10)."""

        # A mensagem excluida sai das listas (T068).
        statement = statement.where(MessageModel.deleted_at.is_(None))
        if after is not None:
            after_at, after_id = after
            after_uuid = uuid.UUID(after_id)
            # Depois do ultimo item visto na ordem decrescente `(created_at, id)`.
            statement = statement.where(
                or_(
                    MessageModel.created_at < after_at,
                    and_(
                        MessageModel.created_at == after_at,
                        MessageModel.id < after_uuid,
                    ),
                )
            )
        models = (
            self._session.execute(
                statement.order_by(
                    MessageModel.created_at.desc(), MessageModel.id.desc()
                ).limit(limit + 1)
            )
            .scalars()
            .all()
        )
        return SavedMessagePageRecord(
            items=tuple(_to_message(model) for model in models[:limit]),
            has_more=len(models) > limit,
        )

    def delete_marks_for_message(self, message_id: str) -> None:
        """Apaga a favorita e as marcacoes de categoria de todos na mensagem excluida
        (SPEC-031), na transacao da exclusao (T068; pesquisa R9)."""

        message_uuid = _parse_uuid(message_id)
        if message_uuid is None:
            return
        self._session.execute(
            delete(FavoriteMessageModel).where(
                FavoriteMessageModel.message_id == message_uuid
            )
        )
        self._session.execute(
            delete(MessageCategoryMarkModel).where(
                MessageCategoryMarkModel.message_id == message_uuid
            )
        )

    # Marcacoes de uma pagina (`MarksReader`)

    def marks_for(
        self, user_id: str, message_ids: Sequence[str]
    ) -> dict[str, ViewerMarks]:
        uuids = _parse_uuids(message_ids)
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
            categories.setdefault(str(message_id), []).append(
                CategoryRef(str(category_id), name)
            )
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
        # A editada continua favorita e categorizada, com o texto novo e `editedAt` (T069).
        kind=MessageKind(model.kind),
        edited_at=model.edited_at,
        # SPEC-030 (T061): a figurinha fixada ou salva continua com o id.
        sticker_id=model.sticker_id,
        # SPEC-029 (R7): a favorita com anexo continua com eles.
        attachments=attachments_of(model),
    )


def _to_category(
    model: MessageCategoryModel, messages_count: int
) -> MessageCategoryRecord:
    return MessageCategoryRecord(
        id=str(model.id),
        name=model.name,
        messages_count=int(messages_count),
        created_at=model.created_at,
    )


def _parse_uuids(values: Sequence[str]) -> list[uuid.UUID]:
    """Os identificadores validos, sem repetir; os que nao sao UUID nao existem."""

    return [
        parsed
        for parsed in (_parse_uuid(value) for value in dict.fromkeys(values))
        if parsed is not None
    ]


def _parse_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except (ValueError, AttributeError, TypeError):
        return None
