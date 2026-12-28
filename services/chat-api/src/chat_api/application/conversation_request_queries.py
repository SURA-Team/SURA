"""Consultas de Solicitacoes: as pastas e o contador (SPEC-023, pesquisa R10).

- `listConversationRequests` sem busca nem filtro: pagina no banco, por cursor
  `(last_activity_at, id)`, da atividade mais recente (o mesmo cursor da lista
  principal).
- Com busca ou filtro (historia 3): o Chat nao guarda nome nem propriedade (SPEC-022,
  R4). Le a pasta inteira, resolve os remetentes pelo cache de perfis (lotes de 100 em
  `lookupUserDirectory`) e o tipo das propriedades, filtra, ordena e corta pelo mesmo
  cursor. A busca e pelo nome, sem acento e sem diferenca de maiusculas, como no Servico
  de Usuarios. Com `propertyType` e Estrutura Organizacional fora do ar, HTTP 503; o
  remetente sem lotacao nao corresponde a nenhum tipo.
- So entram as conversas 1 pra 1 com a primeira mensagem da solicitacao; o `excerpt` e o
  comeco dela, e `requestedAt`, a hora dela.
- O remetente e o colega da conversa, resolvido como na SPEC-022; o inativo vem com
  `status` `inactive`. Sem o Servico de Usuarios, HTTP 503.
- `getConversationRequestsSummary`: so no banco do Chat; as arquivadas nao contam
  (FR-005, DEC-015 q6).
- Entrega implicita (SPEC-025, T060; decisao D2): depois de a resposta estar montada,
  cada solicitacao devolvida grava a entrega ate a ultima mensagem (`last_seq`), onde ela
  esta acima de `delivered_seq`, numa transacao propria; uma falha fica no log e nao muda
  a resposta. A leitura continua escondida ate o aceite (decisao D4).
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
from chat_api.application.receipt_service import ImplicitDelivery, ReceiptService
from chat_api.domain.conversation_request import RequestStatus
from chat_api.domain.markdown import strip_markdown
from chat_api.domain.message import Message
from chat_api.domain.permissions import Principal
from chat_api.domain.search_text import matches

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


def excerpt_of(message: Message | None) -> str:
    """Os primeiros 120 pontos de codigo Unicode do texto da mensagem, sem os simbolos da
    marcacao, como na previa da lista de conversas (SPEC-032).

    Vazio na mensagem apagada: o texto dela fica no banco, mas nenhuma leitura o devolve
    (SPEC-031; ADR-059, item 5).
    """

    if message is None or message.is_deleted or message.body is None:
        return ""
    return strip_markdown(message.body)[:EXCERPT_MAX_LENGTH]


@dataclass(frozen=True, slots=True)
class ConversationRequestPage:
    items: tuple[ConversationRequestView, ...]
    next_cursor: str | None


class ConversationRequestQueries:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        *,
        receipts: ReceiptService | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        # SPEC-025: sem ele, nenhuma entrega implicita e gravada.
        self._receipts = receipts

    def list_requests(
        self,
        principal: Principal,
        *,
        folder: RequestFolder,
        cursor: str | None,
        limit: int,
        access_token: str | None,
        correlation_id: str | None,
        search: str | None = None,
        property_type: PropertyType | None = None,
    ) -> ConversationRequestPage:
        """Pagina de Solicitacoes ou de Solicitacoes Arquivadas."""

        user_id = _user_id(principal)
        after = decode_cursor(cursor, limit) if cursor is not None else None
        with self._unit_of_work() as repos:
            if search is None and property_type is None:
                rows = repos.conversations.list_request_page(
                    user_id, folder.status, after, limit + 1
                )
            else:
                rows = self._filtered(
                    repos.conversations.list_request_folder(user_id, folder.status),
                    repos,
                    user_id,
                    search,
                    property_type,
                    after,
                    correlation_id,
                )[: limit + 1]
            page_rows = rows[:limit]
            items = self._items(repos, user_id, page_rows, access_token, correlation_id)

        next_cursor = None
        if len(rows) > limit and page_rows:
            last = page_rows[-1].conversation
            next_cursor = encode_cursor(last.last_activity_at, last.id, limit)
        self._record_implicit_delivery(user_id, page_rows, correlation_id)
        return ConversationRequestPage(items=items, next_cursor=next_cursor)

    def _record_implicit_delivery(
        self,
        user_id: str,
        rows: list[CurrentParticipation],
        correlation_id: str | None,
    ) -> None:
        """Entrega implicita ate a ultima mensagem de cada solicitacao devolvida (decisao
        D2), so onde ha o que gravar, como em `ConversationQueries`."""

        if self._receipts is None:
            return
        deliveries = [
            ImplicitDelivery(
                row.conversation.id, row.conversation.shape.type, row.conversation.last_seq
            )
            for row in rows
            if row.conversation.last_seq > row.participation.delivered_seq
        ]
        if deliveries:
            self._receipts.record_implicit_delivery(user_id, deliveries, correlation_id)

    def _filtered(
        self,
        folder_rows: list[CurrentParticipation],
        repos: Repositories,
        user_id: str,
        search: str | None,
        property_type: PropertyType | None,
        after: tuple[datetime, str] | None,
        correlation_id: str | None,
    ) -> list[CurrentParticipation]:
        """A pasta inteira filtrada pelo nome e pelo tipo da propriedade de quem enviou,
        ja na ordem da lista e depois do cursor."""

        senders = _senders(repos, user_id, [row.conversation.id for row in folder_rows])
        entries = self._profiles.directory_entries(
            [sender for sender in senders.values() if sender], correlation_id
        )
        types: dict[str, str | None] = {}
        if property_type is not None:
            property_ids = [e.property_id for e in entries.values() if e.property_id]
            refs = (
                self._profiles.properties_or_unavailable(property_ids, correlation_id)
                if property_ids
                else {}
            )
            types = {property_id: ref.type for property_id, ref in refs.items()}

        kept = []
        for row in folder_rows:
            entry = entries.get(senders.get(row.conversation.id) or "")
            if search is not None and not matches(entry.name if entry else None, search):
                continue
            if property_type is not None:
                sender_type = types.get(entry.property_id) if entry and entry.property_id else None
                if sender_type != property_type.value:
                    continue
            if after is not None and not _is_after(row, after):
                continue
            kept.append(row)
        return kept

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
        senders = _senders(repos, user_id, [row.conversation.id for row in rows])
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
                    excerpt=excerpt_of(first),
                )
            )
        return tuple(items)


def _senders(
    repos: Repositories, user_id: str, conversation_ids: list[str]
) -> dict[str, str | None]:
    """O colega de cada conversa 1 pra 1: quem enviou a solicitacao."""

    participants = repos.conversations.current_participations_for(conversation_ids)
    return {
        conversation_id: next((p.user_id for p in periods if p.user_id != user_id), None)
        for conversation_id, periods in participants.items()
    }


def _is_after(row: CurrentParticipation, after: tuple[datetime, str]) -> bool:
    """Depois do cursor `(last_activity_at, id)`, na ordem decrescente da lista."""

    after_at, after_id = after
    at = row.conversation.last_activity_at
    return at < after_at or (at == after_at and row.conversation.id < after_id)


def _user_id(principal: Principal) -> str:
    # `get_principal` ja recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
