"""Marcacoes pessoais das mensagens: favoritas (SPEC-034, historia 2; T044) e categorias
(historia 3; T059).

`favoriteMessage`, `unfavoriteMessage` e `listFavoriteMessages` (pesquisa R8, R10 e R15);
`listMessageCategories`, `createMessageCategory`, `renameMessageCategory`,
`deleteMessageCategory`, `setMessageCategories` e `listCategoryMessages` (R10 e R11).

- Favoritar exige a conversa de que a pessoa participa hoje: quem nunca participou e
  quem saiu recebem 404 `CONVERSATION_NOT_FOUND`, a resposta da conversa inexistente
  (ADR-019; D-034-3, decidida pela Tech Lead em 2026-12-14). Depois, a mensagem que ela
  le (`readable_message`); inexistente, de outra conversa ou de antes da entrada: 404
  `MESSAGE_NOT_FOUND` (a excluida da SPEC-031 tambem, pela D-034-4, na T068). Favoritar
  de novo nao muda nada.
- Desfavoritar nao confere nada: so apaga a marcacao da propria pessoa e responde 204,
  sem revelar se a conversa ou a mensagem existem (N8).
- A lista e de todas as conversas, da mensagem mais recente para a mais antiga, por
  cursor opaco `(messages.created_at, messages.id)` com o `limit`, no formato do cursor de
  `listConversations`. Nao refaz a conferencia de leitura: a favorita de uma conversa de
  que a pessoa saiu continua (cenario 2.5). Os autores e o colega das conversas 1 pra 1
  sao resolvidos num lote so, pelo cache de perfis, e as propriedades em outro (R15).
- Categorias: ate 20 por pessoa e nome repetido pela chave do dominio
  (`category_name_key`), conferidos sob a trava da pessoa, tomada tambem ao renomear,
  excluir e marcar, para uma exclusao nao correr com uma marcacao. A categoria de outra
  pessoa responde como inexistente (404 `MESSAGE_CATEGORY_NOT_FOUND`).
- Categorizar segue a conferencia de favoritar (conversa, depois mensagem) e, por fim,
  recusa a categoria que nao e da pessoa sem mudar nada. A lista da categoria segue a das
  favoritas, sem refazer a conferencia de leitura.
- Nenhuma marcacao gera evento (N4). O log leva a acao e os identificadores, nunca o
  texto da mensagem nem o nome da categoria (pesquisa R12).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from chat_api.application.conversation_queries import (
    PropertyView,
    decode_cursor,
    encode_cursor,
)
from chat_api.application.errors import (
    ConversationNotFoundError,
    InvalidCursorError,
    MessageCategoryLimitReachedError,
    MessageCategoryNameTakenError,
    MessageCategoryNotFoundError,
    MessageNotFoundError,
)
from chat_api.application.message_service import MessageView, profile_or_unavailable
from chat_api.application.ports.directory import StructureRef
from chat_api.application.ports.repositories import (
    MessageCategoryRecord,
    Repositories,
    SavedMessagePageRecord,
    UnitOfWork,
)
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.conversation import ChannelKind, Conversation, ConversationType
from chat_api.domain.message import Message
from chat_api.domain.permissions import Principal
from chat_api.domain.saved_messages import (
    MAX_CATEGORIES_PER_USER,
    NO_MARKS,
    ViewerMarks,
    category_name_key,
    normalize_category_name,
)

ACTION_FAVORITE = "favorite"
ACTION_UNFAVORITE = "unfavorite"
ACTION_SET_CATEGORIES = "setCategories"
ACTION_CREATE_CATEGORY = "createCategory"
ACTION_RENAME_CATEGORY = "renameCategory"
ACTION_DELETE_CATEGORY = "deleteCategory"


@dataclass(frozen=True, slots=True)
class SavedConversationView:
    """`SavedMessageConversation`: de onde a mensagem salva veio, com os campos de
    `ConversationSummary` que dizem isso."""

    id: str
    type: ConversationType
    channel_kind: ChannelKind | None = None
    name: str | None = None
    counterpart: ChatProfile | None = None
    property: PropertyView | None = None


@dataclass(frozen=True, slots=True)
class SavedMessageView:
    """`SavedMessage`: a mensagem, as marcacoes da pessoa e a conversa dela."""

    message: MessageView
    marks: ViewerMarks
    conversation: SavedConversationView


@dataclass(frozen=True, slots=True)
class SavedMessagePageView:
    items: tuple[SavedMessageView, ...]
    next_cursor: str | None
    total_count: int


class SavedMessagesLogPort(Protocol):
    """Log tecnico das marcacoes pessoais, sem o texto da mensagem."""

    def saved_message_changed(
        self,
        *,
        correlation_id: str | None,
        action: str,
        conversation_id: str,
        message_id: str,
    ) -> None: ...

    def message_category_changed(
        self,
        *,
        correlation_id: str | None,
        action: str,
        category_id: str,
    ) -> None: ...


@dataclass(frozen=True, slots=True)
class _PageFacts:
    """O que a pagina leu do banco, na mesma transacao."""

    page: SavedMessagePageRecord
    total_count: int
    marks: dict[str, ViewerMarks]
    conversations: dict[str, Conversation]
    counterparts: dict[str, str | None]


class SavedMessageService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        log: SavedMessagesLogPort,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        self._log = log

    def favorite_message(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        *,
        correlation_id: str | None,
    ) -> None:
        """Favorita a mensagem que a pessoa le; repetir responde igual, sem mudanca."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            message = readable_message_or_raise(repos, conversation_id, message_id, user_id)
            repos.saved_messages.add_favorite(user_id, message)
        self._log.saved_message_changed(
            correlation_id=correlation_id,
            action=ACTION_FAVORITE,
            conversation_id=conversation_id,
            message_id=message_id,
        )

    def unfavorite_message(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        *,
        correlation_id: str | None,
    ) -> None:
        """Tira a favorita da pessoa, se havia; nada e conferido nem revelado (N8)."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            repos.saved_messages.remove_favorite(user_id, message_id)
        self._log.saved_message_changed(
            correlation_id=correlation_id,
            action=ACTION_UNFAVORITE,
            conversation_id=conversation_id,
            message_id=message_id,
        )

    def list_favorite_messages(
        self,
        principal: Principal,
        *,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> SavedMessagePageView:
        """Favoritas de todas as conversas, da mensagem mais recente para a mais antiga."""

        user_id = _user_id(principal)
        after = decode_saved_cursor(cursor, limit) if cursor is not None else None
        with self._unit_of_work() as repos:
            page = repos.saved_messages.list_favorites(user_id, after, limit)
            facts = _page_facts(
                repos, user_id, page, repos.saved_messages.count_favorites(user_id)
            )
        return self._present(user_id, facts, limit, access_token, correlation_id)

    # Categorias (historia 3)

    def list_categories(self, principal: Principal) -> list[MessageCategoryRecord]:
        """As categorias da pessoa, da mais antiga para a mais nova, com a contagem."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            return repos.saved_messages.list_categories(user_id)

    def create_category(
        self, principal: Principal, name: str, *, correlation_id: str | None
    ) -> MessageCategoryRecord:
        """Cria a categoria; 409 na 21a e no nome que a pessoa ja usa."""

        user_id = _user_id(principal)
        normalized = normalize_category_name(name)
        with self._unit_of_work() as repos:
            repos.saved_messages.lock_owner(user_id)
            if repos.saved_messages.count_categories(user_id) >= MAX_CATEGORIES_PER_USER:
                raise MessageCategoryLimitReachedError
            record = repos.saved_messages.create_category(
                user_id, normalized, category_name_key(normalized)
            )
            if record is None:
                raise MessageCategoryNameTakenError
        self._log.message_category_changed(
            correlation_id=correlation_id, action=ACTION_CREATE_CATEGORY, category_id=record.id
        )
        return record

    def rename_category(
        self,
        principal: Principal,
        category_id: str,
        name: str,
        *,
        correlation_id: str | None,
    ) -> MessageCategoryRecord:
        """Troca o nome; as marcacoes ficam. O mesmo nome, ou so outra caixa, e aceito."""

        user_id = _user_id(principal)
        normalized = normalize_category_name(name)
        with self._unit_of_work() as repos:
            repos.saved_messages.lock_owner(user_id)
            current = repos.saved_messages.get_category(user_id, category_id)
            if current is None:
                raise MessageCategoryNotFoundError
            if not repos.saved_messages.rename_category(
                user_id, current.id, normalized, category_name_key(normalized)
            ):
                raise MessageCategoryNameTakenError
        self._log.message_category_changed(
            correlation_id=correlation_id, action=ACTION_RENAME_CATEGORY, category_id=current.id
        )
        return MessageCategoryRecord(
            id=current.id,
            name=normalized,
            messages_count=current.messages_count,
            created_at=current.created_at,
        )

    def delete_category(
        self, principal: Principal, category_id: str, *, correlation_id: str | None
    ) -> None:
        """Exclui a categoria e as marcacoes dela; as mensagens ficam (cenario 3.4)."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            repos.saved_messages.lock_owner(user_id)
            if not repos.saved_messages.delete_category(user_id, category_id):
                raise MessageCategoryNotFoundError
        self._log.message_category_changed(
            correlation_id=correlation_id, action=ACTION_DELETE_CATEGORY, category_id=category_id
        )

    def set_message_categories(
        self,
        principal: Principal,
        conversation_id: str,
        message_id: str,
        category_ids: Sequence[str],
        *,
        correlation_id: str | None,
    ) -> None:
        """Deixa a mensagem exatamente nas categorias pedidas; vazia tira de todas."""

        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            message = readable_message_or_raise(repos, conversation_id, message_id, user_id)
            repos.saved_messages.lock_owner(user_id)
            owned = repos.saved_messages.owned_category_ids(user_id, category_ids)
            if len(owned) != len(set(category_ids)):
                raise MessageCategoryNotFoundError
            repos.saved_messages.set_message_categories(user_id, message, category_ids)
        self._log.saved_message_changed(
            correlation_id=correlation_id,
            action=ACTION_SET_CATEGORIES,
            conversation_id=conversation_id,
            message_id=message_id,
        )

    def list_category_messages(
        self,
        principal: Principal,
        category_id: str,
        *,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> SavedMessagePageView:
        """Mensagens da categoria, de todas as conversas, da mais recente para a mais antiga."""

        user_id = _user_id(principal)
        after = decode_saved_cursor(cursor, limit) if cursor is not None else None
        with self._unit_of_work() as repos:
            category = repos.saved_messages.get_category(user_id, category_id)
            if category is None:
                raise MessageCategoryNotFoundError
            page = repos.saved_messages.list_category_messages(user_id, category.id, after, limit)
            facts = _page_facts(
                repos,
                user_id,
                page,
                repos.saved_messages.count_category_messages(user_id, category.id),
            )
        return self._present(user_id, facts, limit, access_token, correlation_id)

    def _present(
        self,
        user_id: str,
        facts: _PageFacts,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> SavedMessagePageView:
        messages = [m for m in facts.page.items if m.conversation_id in facts.conversations]
        profile_ids = list(
            dict.fromkeys(
                [m.author_user_id for m in messages]
                + [uid for uid in facts.counterparts.values() if uid is not None]
            )
        )
        profiles = (
            self._profiles.resolve(
                profile_ids, access_token=access_token, correlation_id=correlation_id
            )
            if profile_ids
            else {}
        )
        property_ids = list(
            dict.fromkeys(
                conversation.shape.property_id
                for conversation in facts.conversations.values()
                if conversation.shape.channel_kind is ChannelKind.PROPERTY
                and conversation.shape.property_id
            )
        )
        properties = (
            self._profiles.properties(property_ids, correlation_id) if property_ids else {}
        )
        labels = {
            conversation_id: _conversation_view(
                conversation, facts.counterparts.get(conversation_id), profiles, properties
            )
            for conversation_id, conversation in facts.conversations.items()
        }
        items = tuple(
            SavedMessageView(
                message=MessageView(
                    message=message,
                    author=profile_or_unavailable(message.author_user_id, profiles),
                    show_client_message_id=message.author_user_id == user_id,
                ),
                marks=facts.marks.get(message.id, NO_MARKS),
                conversation=labels[message.conversation_id],
            )
            for message in messages
        )
        next_cursor = None
        if facts.page.has_more and facts.page.items:
            last = facts.page.items[-1]
            next_cursor = encode_cursor(last.created_at, last.id, limit)
        return SavedMessagePageView(
            items=items, next_cursor=next_cursor, total_count=facts.total_count
        )


def readable_message_or_raise(
    repos: Repositories, conversation_id: str, message_id: str, user_id: str
) -> Message:
    """A mensagem que a pessoa pode marcar: 404 da conversa, depois 404 da mensagem.

    A conversa inexistente e a de que a pessoa nao participa hoje tem a mesma resposta
    (ADR-019). `setMessageCategories` usa a mesma conferencia.
    """

    conversation = repos.conversations.get(conversation_id)
    participation = (
        repos.conversations.get_current_participation(conversation_id, user_id)
        if conversation is not None
        else None
    )
    if participation is None:
        raise ConversationNotFoundError
    message = repos.message_reader.readable_message(conversation_id, message_id, user_id)
    if message is None:
        raise MessageNotFoundError
    return message


def decode_saved_cursor(cursor: str, limit: int) -> tuple[datetime, str]:
    """O cursor `(created_at, id)` da ultima mensagem vista; o `id` precisa ser UUID."""

    created_at, message_id = decode_cursor(cursor, limit)
    try:
        uuid.UUID(message_id)
    except ValueError as exc:
        raise InvalidCursorError from exc
    return created_at, message_id


def _page_facts(
    repos: Repositories, user_id: str, page: SavedMessagePageRecord, total_count: int
) -> _PageFacts:
    """Marcacoes, conversas e o colega das conversas 1 pra 1 dos itens da pagina."""

    conversation_ids = list(dict.fromkeys(m.conversation_id for m in page.items))
    conversations = {
        conversation_id: conversation
        for conversation_id in conversation_ids
        if (conversation := repos.conversations.get(conversation_id)) is not None
    }
    direct_ids = [
        conversation_id
        for conversation_id, conversation in conversations.items()
        if conversation.shape.type is ConversationType.DIRECT
    ]
    current = repos.conversations.current_participations_for(direct_ids) if direct_ids else {}
    counterparts: dict[str, str | None] = {}
    for conversation_id in direct_ids:
        counterpart = _other(user_id, [p.user_id for p in current.get(conversation_id, [])])
        if counterpart is None:
            # Sem o periodo vigente de um dos dois, o colega vem do historico da conversa.
            counterpart = _other(
                user_id,
                [p.user_id for p in repos.conversations.list_participations(conversation_id)],
            )
        counterparts[conversation_id] = counterpart
    return _PageFacts(
        page=page,
        total_count=total_count,
        marks=repos.saved_messages.marks_for(user_id, [m.id for m in page.items]),
        conversations=conversations,
        counterparts=counterparts,
    )


def _other(user_id: str, user_ids: Sequence[str]) -> str | None:
    return next((uid for uid in user_ids if uid != user_id), None)


def _conversation_view(
    conversation: Conversation,
    counterpart_id: str | None,
    profiles: dict[str, ChatProfile],
    properties: dict[str, StructureRef],
) -> SavedConversationView:
    shape = conversation.shape
    property_view = None
    if shape.channel_kind is ChannelKind.PROPERTY:
        property_id = shape.property_id or ""
        ref = properties.get(property_id)
        property_view = (
            PropertyView(id=property_id, name=ref.name, status=ref.status)
            if ref is not None
            else PropertyView(id=property_id)
        )
    return SavedConversationView(
        id=conversation.id,
        type=shape.type,
        channel_kind=shape.channel_kind,
        name=shape.name,
        counterpart=profile_or_unavailable(counterpart_id, profiles)
        if counterpart_id is not None
        else None,
        property=property_view,
    )


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
