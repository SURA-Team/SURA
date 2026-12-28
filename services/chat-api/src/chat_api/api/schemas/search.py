"""Entradas e saidas da busca no historico, em camelCase (ADR-010) - SPEC-033 (T020).

Formatos do Contrato OpenAPI de Chat: os parametros de `searchMessages` e de
`listSearchPeople`, e os esquemas `MessageSearchResult` e `MessageSearchPage`. Os
parametros sao estritos (ADR-011): desconhecido ou repetido, HTTP 400.
"""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import AwareDatetime, Field, StringConstraints

from chat_api.api.schemas.conversations import present_profile
from chat_api.api.schemas.saved_messages import (
    DEFAULT_SAVED_PAGE_LIMIT,
    MAX_SAVED_PAGE_LIMIT,
    present_saved_message,
)
from chat_api.api.validation import StrictModel
from chat_api.application.message_search_service import (
    MessageSearchPageView,
    MessageSearchResultView,
    SearchPeoplePageView,
)
from chat_api.application.ports.repositories import MessageSearchFilters

SearchText = Annotated[str, StringConstraints(min_length=2, max_length=100)]
CursorText = Annotated[str, StringConstraints(min_length=1, max_length=512)]
PageLimit = Annotated[int, Field(ge=1, le=MAX_SAVED_PAGE_LIMIT)]


class MessageSearchQuery(StrictModel):
    """Parametros de `searchMessages`. O minimo de 2 letras depois da normalizacao e a
    exigencia de um filtro sem `q` ficam no dominio (`validate_search_query`)."""

    q: SearchText | None = None
    senderId: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None
    createdFrom: AwareDatetime | None = None
    createdTo: AwareDatetime | None = None
    conversationId: str | None = None
    categoryId: str | None = None
    cursor: CursorText | None = None
    limit: PageLimit = DEFAULT_SAVED_PAGE_LIMIT

    def filters(self) -> MessageSearchFilters:
        return MessageSearchFilters(
            sender_id=self.senderId,
            created_from=self.createdFrom,
            created_to=self.createdTo,
            conversation_id=self.conversationId,
            category_id=self.categoryId,
        )


class SearchPeopleQuery(StrictModel):
    """Parametros de `listSearchPeople`."""

    search: SearchText | None = None
    cursor: CursorText | None = None
    limit: PageLimit = DEFAULT_SAVED_PAGE_LIMIT


def present_search_result(view: MessageSearchResultView) -> dict[str, Any]:
    """`MessageSearchResult`: o `SavedMessage` mais o trecho e, na solicitacao ainda nao
    aceita, o `requestStatus`."""

    body = present_saved_message(view.message, view.marks, view.conversation)
    body["excerpt"] = view.excerpt
    if view.request_status is not None:
        body["requestStatus"] = view.request_status
    return body


def present_search_page(page: MessageSearchPageView) -> dict[str, Any]:
    """Dados de `MessageSearchPage`, sem `totalCount` (plano, N5)."""

    return {
        "items": [present_search_result(item) for item in page.items],
        "nextCursor": page.next_cursor,
    }


def present_people_page(page: SearchPeoplePageView) -> dict[str, Any]:
    """Dados de `listSearchPeople`."""

    return {
        "items": [present_profile(profile) for profile in page.items],
        "nextCursor": page.next_cursor,
    }
