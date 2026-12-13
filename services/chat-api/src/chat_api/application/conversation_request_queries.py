"""Consultas de Solicitacoes: as pastas e o contador (SPEC-023, pesquisa R10).

Aqui ficam, por enquanto, os tipos devolvidos as rotas. A lista e o resumo entram com a
historia de usuario 1 (T031) e a busca e o filtro, com a historia 3 (T049).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from chat_api.application.profile_resolver import ChatProfile
from chat_api.domain.conversation_request import RequestStatus

# Tamanho maximo do `excerpt`, em pontos de codigo Unicode (modelo de dados).
EXCERPT_MAX_LENGTH = 120


class RequestFolder(StrEnum):
    """`folder` de `listConversationRequests`."""

    INBOX = "inbox"
    ARCHIVED = "archived"

    @property
    def status(self) -> RequestStatus:
        return RequestStatus.PENDING if self is RequestFolder.INBOX else RequestStatus.ARCHIVED


class PropertyType(StrEnum):
    """`PropertyType` do contrato: Sede ou Hotel (DEC-015 q7, FEAT-ORG-002)."""

    HEADQUARTERS = "headquarters"
    HOTEL = "hotel"


@dataclass(frozen=True, slots=True)
class ConversationRequestView:
    """`ConversationRequest` do contrato."""

    conversation_id: str
    status: RequestStatus
    sender: ChatProfile
    requested_at: datetime
    last_activity_at: datetime
    excerpt: str


def excerpt_of(body: str) -> str:
    """Os primeiros 120 pontos de codigo Unicode do texto da mensagem."""

    return body[:EXCERPT_MAX_LENGTH]
