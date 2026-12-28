"""Busca no historico: `searchMessages` e `listSearchPeople` (SPEC-033, T019, T030 e T039).

- `searchMessages` (pesquisa R1, R3, R4 e R6): confere `q` e os filtros (`q` de 2 letras
  ou numeros; sem `q`, ao menos um filtro; `createdTo` depois de `createdFrom`; a
  categoria da propria pessoa, senao 404 `MESSAGE_CATEGORY_NOT_FOUND`), busca so dentro dos
  periodos de quem busca e monta cada resultado como as favoritas: a mensagem com
  `viewerMarks` (`MarksReader`, SPEC-034), a conversa (autores e colega pelo cache de
  perfis, propriedades por `lookupPropertiesByIds`), o trecho e o `requestStatus` da
  solicitacao ainda nao aceita. O cursor e o das favoritas, `(created_at, id)` com o
  `limit`.
- A conversa que a pessoa nao le, em `conversationId`, devolve pagina vazia, igual a de
  uma conversa sem resultado, sem 404 (ADR-019; plano, N3).
- `listSearchPeople` (R5): quem esteve nas conversas enquanto a pessoa podia le-las, mais
  ela mesma, com os nomes do Servico de Usuarios pelo cache de perfis (sem ele, 503),
  filtrados pelo trecho do nome, ordenados pelo nome e paginados por `(nome normalizado,
  id)`.
- Uma linha de log tecnico por chamada, sem o texto, o trecho, o nome da categoria nem a
  pessoa filtrada (R8; plano, N7).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from chat_api.application.conversation_queries import encode_cursor
from chat_api.application.errors import (
    InvalidCursorError,
    InvalidFieldError,
    MessageCategoryNotFoundError,
)
from chat_api.application.message_service import MessageView, profile_or_unavailable
from chat_api.application.ports.repositories import (
    MessageSearchFilters,
    MessageSearchPageRecord,
    SavedMessagePageRecord,
    UnitOfWork,
)
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.application.saved_message_service import (
    SavedConversationView,
    _conversation_view,
    _page_facts,
    _PageFacts,
    decode_saved_cursor,
)
from chat_api.domain.conversation import ChannelKind
from chat_api.domain.message_search import (
    InvalidSearchQueryError,
    build_excerpt,
    decode_people_cursor,
    encode_people_cursor,
    people_sort_key,
    validate_search_query,
)
from chat_api.domain.permissions import Principal
from chat_api.domain.saved_messages import NO_MARKS, ViewerMarks
from chat_api.domain.search_text import matches

ACTION_SEARCH_MESSAGES = "searchMessages"
ACTION_LIST_SEARCH_PEOPLE = "listSearchPeople"


@dataclass(frozen=True, slots=True)
class MessageSearchResultView:
    """`MessageSearchResult`: a mensagem, as marcacoes da pessoa, a conversa, o trecho e o
    estado da solicitacao ainda nao aceita."""

    message: MessageView
    marks: ViewerMarks
    conversation: SavedConversationView
    excerpt: str
    request_status: str | None = None


@dataclass(frozen=True, slots=True)
class MessageSearchPageView:
    items: tuple[MessageSearchResultView, ...]
    next_cursor: str | None


@dataclass(frozen=True, slots=True)
class SearchPeoplePageView:
    items: tuple[ChatProfile, ...]
    next_cursor: str | None


class SearchLogPort(Protocol):
    """Log tecnico da busca, sem o texto buscado (R8)."""

    def search_finished(
        self,
        *,
        correlation_id: str | None,
        action: str,
        has_text: bool,
        filters: dict[str, bool],
        result_count: int,
        elapsed_ms: int,
    ) -> None: ...


class MessageSearchService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        log: SearchLogPort,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        self._log = log
        self._clock = clock

    def search_messages(
        self,
        principal: Principal,
        *,
        q: str | None,
        filters: MessageSearchFilters,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> MessageSearchPageView:
        started = self._clock()
        user_id = _user_id(principal)
        try:
            search = validate_search_query(q, has_filters=filters.any())
        except InvalidSearchQueryError as exc:
            raise InvalidFieldError(exc.field) from exc
        if (
            filters.created_from is not None
            and filters.created_to is not None
            and filters.created_to <= filters.created_from
        ):
            raise InvalidFieldError("createdTo")
        after = decode_saved_cursor(cursor, limit) if cursor is not None else None

        with self._unit_of_work() as repos:
            if filters.category_id is not None and not repos.saved_messages.owned_category_ids(
                user_id, [filters.category_id]
            ):
                # De outra pessoa ou inexistente: a mesma resposta (ADR-019).
                raise MessageCategoryNotFoundError
            page = repos.message_search.search(
                user_id,
                search,
                filters,
                after,
                limit,
            )
            facts = _page_facts(
                repos,
                user_id,
                SavedMessagePageRecord(
                    items=tuple(hit.message for hit in page.items), has_more=page.has_more
                ),
                0,
            )

        view = self._present(
            user_id,
            page,
            facts,
            search.words if search is not None else None,
            limit,
            access_token,
            correlation_id,
        )
        self._log.search_finished(
            correlation_id=correlation_id,
            action=ACTION_SEARCH_MESSAGES,
            has_text=search is not None,
            filters={
                "sender": filters.sender_id is not None,
                "createdFrom": filters.created_from is not None,
                "createdTo": filters.created_to is not None,
                "conversation": filters.conversation_id is not None,
                "category": filters.category_id is not None,
                "cursor": cursor is not None,
            },
            result_count=len(view.items),
            elapsed_ms=round((self._clock() - started) * 1000),
        )
        return view

    def list_search_people(
        self,
        principal: Principal,
        *,
        search: str | None,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> SearchPeoplePageView:
        started = self._clock()
        user_id = _user_id(principal)
        after = None
        if cursor is not None:
            after = decode_people_cursor(cursor, limit)
            if after is None:
                raise InvalidCursorError
        with self._unit_of_work() as repos:
            people_ids = repos.message_search.people_ids(user_id)
        candidate_ids = list(dict.fromkeys([user_id, *people_ids]))
        # Sem o Servico de Usuarios, `DependencyUnavailableError` (HTTP 503).
        entries = self._profiles.directory_entries(candidate_ids, correlation_id)
        ordered = sorted(
            (
                entry
                for entry in entries.values()
                if search is None or matches(entry.name, search)
            ),
            key=lambda entry: people_sort_key(entry.name, entry.id),
        )
        if after is not None:
            ordered = [e for e in ordered if people_sort_key(e.name, e.id) > after]
        chosen = ordered[:limit]
        profiles = (
            self._profiles.profiles_for(
                chosen, access_token=access_token, correlation_id=correlation_id
            )
            if chosen
            else {}
        )
        next_cursor = None
        if len(ordered) > limit and chosen:
            last = chosen[-1]
            name_key, last_id = people_sort_key(last.name, last.id)
            next_cursor = encode_people_cursor(name_key, last_id, limit)
        view = SearchPeoplePageView(
            items=tuple(profiles[entry.id] for entry in chosen if entry.id in profiles),
            next_cursor=next_cursor,
        )
        self._log.search_finished(
            correlation_id=correlation_id,
            action=ACTION_LIST_SEARCH_PEOPLE,
            has_text=search is not None,
            filters={"cursor": cursor is not None},
            result_count=len(view.items),
            elapsed_ms=round((self._clock() - started) * 1000),
        )
        return view

    def _present(
        self,
        user_id: str,
        page: MessageSearchPageRecord,
        facts: _PageFacts,
        words: tuple[str, ...] | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> MessageSearchPageView:
        conversations = facts.conversations
        counterparts = facts.counterparts
        marks = facts.marks
        hits = [hit for hit in page.items if hit.message.conversation_id in conversations]
        profile_ids = list(
            dict.fromkeys(
                [hit.message.author_user_id for hit in hits]
                + [uid for uid in counterparts.values() if uid is not None]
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
                for conversation in conversations.values()
                if conversation.shape.channel_kind is ChannelKind.PROPERTY
                and conversation.shape.property_id
            )
        )
        properties = (
            self._profiles.properties(property_ids, correlation_id) if property_ids else {}
        )
        labels = {
            conversation_id: _conversation_view(
                conversation, counterparts.get(conversation_id), profiles, properties
            )
            for conversation_id, conversation in conversations.items()
        }
        items = tuple(
            MessageSearchResultView(
                message=MessageView(
                    message=hit.message,
                    author=profile_or_unavailable(hit.message.author_user_id, profiles),
                    show_client_message_id=hit.message.author_user_id == user_id,
                ),
                marks=marks.get(hit.message.id, NO_MARKS),
                conversation=labels[hit.message.conversation_id],
                excerpt=build_excerpt(hit.message.body, words),
                request_status=hit.request_status,
            )
            for hit in hits
        )
        next_cursor = None
        if page.has_more and page.items:
            last = page.items[-1].message
            next_cursor = encode_cursor(last.created_at, last.id, limit)
        return MessageSearchPageView(items=items, next_cursor=next_cursor)


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
