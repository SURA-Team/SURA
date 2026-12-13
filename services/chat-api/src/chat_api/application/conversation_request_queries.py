"""Consultas de Solicitacoes: as pastas e o contador (SPEC-023, pesquisa R10).

- `listConversationRequests` sem busca nem filtro: pagina no banco, por cursor
  `(last_activity_at, id)`, da atividade mais recente (o mesmo cursor da lista
  principal). A busca e o filtro entram com a historia de usuario 3 (T049).
- So entram as conversas 1 pra 1 com a primeira mensagem da solicitacao; o `excerpt` e o
  comeco dela, e `requestedAt`, a hora dela.
- O remetente e o colega da conversa, resolvido como na SPEC-022; o inativo vem com
  `status` `inactive`. Sem o Servico de Usuarios, HTTP 503.
- `getConversationRequestsSummary`: so no banco do Chat; as arquivadas nao contam
  (FR-005, DEC-015 q6).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from chat_api.application.conversation_queries import decode_cursor, encode_cursor
from chat_api.application.message_service import profile_or_unavailable
from chat_api.application.ports.repositories import (
    CurrentParticipation,
    Repositories,
    UnitOfWork,
)
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.domain.conversation_request import RequestStatus
from chat_api.domain.permissions import Principal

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


@dataclass(frozen=True, slots=True)
class ConversationRequestPage:
    items: tuple[ConversationRequestView, ...]
    next_cursor: str | None


class ConversationRequestQueries:
    def __init__(self, unit_of_work: UnitOfWork, profiles: ProfileResolver) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles

    def list_requests(
        self,
        principal: Principal,
        *,
        folder: RequestFolder,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> ConversationRequestPage:
        """Pagina de Solicitacoes ou de Solicitacoes Arquivadas, sem busca nem filtro."""

        user_id = _user_id(principal)
        after = decode_cursor(cursor, limit) if cursor is not None else None
        with self._unit_of_work() as repos:
            rows = repos.conversations.list_request_page(
                user_id, folder.status, after, limit + 1
            )
            page_rows = rows[:limit]
            items = self._items(repos, user_id, page_rows, access_token, correlation_id)

        next_cursor = None
        if len(rows) > limit and page_rows:
            last = page_rows[-1].conversation
            next_cursor = encode_cursor(last.last_activity_at, last.id, limit)
        return ConversationRequestPage(items=items, next_cursor=next_cursor)

    def pending_count(self, principal: Principal) -> int:
        with self._unit_of_work() as repos:
            return repos.conversations.count_pending_requests(_user_id(principal))

    def _items(
        self,
        repos: Repositories,
        user_id: str,
        rows: list[CurrentParticipation],
        access_token: str | None,
        correlation_id: str | None,
    ) -> tuple[ConversationRequestView, ...]:
        if not rows:
            return ()
        conversation_ids = [row.conversation.id for row in rows]
        participants = repos.conversations.current_participations_for(conversation_ids)
        senders = {
            conversation_id: next(
                (p.user_id for p in periods if p.user_id != user_id), None
            )
            for conversation_id, periods in participants.items()
        }
        first_messages = repos.messages.get_many_by_seq(
            [
                (row.conversation.id, row.participation.request_first_seq)
                for row in rows
                if row.participation.request_first_seq is not None
            ]
        )
        sender_ids = [sender for sender in senders.values() if sender]
        profiles = (
            self._profiles.resolve(
                sender_ids, access_token=access_token, correlation_id=correlation_id
            )
            if sender_ids
            else {}
        )

        items = []
        for row in rows:
            conversation = row.conversation
            first = first_messages.get(
                (conversation.id, row.participation.request_first_seq or 0)
            )
            sender_id = senders.get(conversation.id)
            items.append(
                ConversationRequestView(
                    conversation_id=conversation.id,
                    status=row.participation.request_status or RequestStatus.PENDING,
                    sender=profile_or_unavailable(sender_id or "", profiles),
                    requested_at=first.created_at if first else conversation.created_at,
                    last_activity_at=conversation.last_activity_at,
                    excerpt=excerpt_of(first.body) if first else "",
                )
            )
        return tuple(items)


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
