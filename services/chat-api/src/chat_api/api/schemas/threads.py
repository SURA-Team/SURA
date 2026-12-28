"""Consulta e saida de `listThreadMessages` (SPEC-030, T052): `ThreadPage` do Contrato
OpenAPI de Chat, em camelCase (ADR-010)."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field, StringConstraints

from chat_api.api.schemas.messages import present_message
from chat_api.api.validation import StrictModel
from chat_api.application.thread_service import (
    DEFAULT_THREAD_PAGE_LIMIT,
    MAX_THREAD_PAGE_LIMIT,
    ThreadPageView,
)


class ThreadQuery(StrictModel):
    """`cursor` e `limit` de `listThreadMessages`."""

    cursor: Annotated[str, StringConstraints(min_length=1, max_length=512)] | None = None
    limit: int = Field(default=DEFAULT_THREAD_PAGE_LIMIT, ge=1, le=MAX_THREAD_PAGE_LIMIT)


def present_thread_page(view: ThreadPageView) -> dict[str, Any]:
    """O `data` de `ThreadPage`: a raiz e as respostas, da mais antiga para a mais recente."""

    return {
        "root": present_message(view.root),
        "items": [present_message(item) for item in view.items],
        "nextCursor": view.next_cursor,
    }
