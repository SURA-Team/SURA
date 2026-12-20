"""Ticket e conexao em tempo real do Chat (SPEC-024; ADR-043, pesquisa R6 e R7).

- `issue_ticket`: ticket opaco de uso unico, valido por 60 segundos, com a sessao e o
  vencimento do access token do pedido. O banco guarda so o resumo SHA-256. O
  colaborador que o Chat tem como inativo recebe 409 `CONVERSATION_ACTION_NOT_ALLOWED`.
- `open_connection`: usa o ticket de forma atomica e confere de novo o colaborador; o
  ticket recusado vira HTTP 401 no *handshake*.
- `close_user_connections`: avisa todas as instancias, pelo `pg_notify`, para fecharem
  as conexoes do colaborador com o motivo informado.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import quote

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    DependencyUnavailableError,
)
from chat_api.application.member_sync_service import utc_now
from chat_api.application.ports.repositories import Repositories, UnitOfWork
from chat_api.domain.member import MemberStatus
from chat_api.domain.realtime import (
    TicketGrant,
    hash_ticket,
    is_connection_expired,
    issue_ticket,
)

REALTIME_DEPENDENCY = "chat-realtime"


@dataclass(frozen=True, slots=True)
class RealtimeTicketView:
    """`RealtimeTicket` do contrato. `ticket` nunca vai a log."""

    ticket: str
    url: str
    expires_at: datetime
    connection_expires_at: datetime


class RealtimeConnectionService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        *,
        public_url: str,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._public_url = public_url
        self._clock = clock

    def issue_ticket(
        self,
        user_id: str,
        session_id: str,
        connection_expires_at: datetime,
        can_contact_restricted: bool = False,
    ) -> RealtimeTicketView:
        """Emite o ticket; `connection_expires_at` e o `exp` do access token do pedido.

        `can_contact_restricted` e a permissao `chat.restrictedProfiles.contact` do
        `Principal` resolvido pela Auth API; vale para a presenca da conexao ate o prazo
        dela (SPEC-027; ADR-062, item 2).
        """

        if not self._public_url:
            # Sem o endereco publico, o aparelho nao teria onde conectar.
            raise DependencyUnavailableError(REALTIME_DEPENDENCY)
        ticket = issue_ticket(self._clock(), connection_expires_at)
        with self._unit_of_work() as repos:
            if not _is_active_in_chat(repos, user_id):
                raise ConversationActionNotAllowedError
            repos.realtime.save_ticket(ticket, user_id, session_id, can_contact_restricted)
        return RealtimeTicketView(
            ticket=ticket.value,
            url=f"{self._public_url}?ticket={quote(ticket.value, safe='')}",
            expires_at=ticket.expires_at,
            connection_expires_at=ticket.connection_expires_at,
        )

    def open_connection(self, ticket_value: str) -> TicketGrant | None:
        """Usa o ticket; `None` quando ausente, vencido, ja usado ou de inativo."""

        if not ticket_value:
            return None
        with self._unit_of_work() as repos:
            grant = repos.realtime.use_ticket(hash_ticket(ticket_value))
            if grant is None or not _is_active_in_chat(repos, grant.user_id):
                return None
        if is_connection_expired(grant.connection_expires_at, self._clock()):
            return None
        return grant

    def close_user_connections(
        self, user_id: str, reason: str, correlation_id: str | None
    ) -> None:
        """Avisa todas as instancias para fecharem as conexoes do colaborador."""

        with self._unit_of_work() as repos:
            repos.notifier.notify_close_user(user_id, reason, correlation_id)


def _is_active_in_chat(repos: Repositories, user_id: str) -> bool:
    """O que `chat_members` diz; sem registro, nao ha inativacao conhecida."""

    member = repos.members.get(user_id)
    return member is None or member.status is MemberStatus.ACTIVE
