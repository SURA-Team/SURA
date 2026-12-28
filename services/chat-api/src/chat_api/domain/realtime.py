"""Regras puras da conexao em tempo real (ADR-043; modelo de dados da SPEC-024).

- O ticket e um valor aleatorio de 32 bytes, devolvido uma vez; o banco guarda so o
  SHA-256 dele. Vale 60 segundos e um uso (pesquisa R7).
- A conexao vale ate o `exp` do access token que pediu o ticket (pesquisa R6). Vencida,
  nao recebe nada e e fechada com o motivo `expired`; na inativacao, com
  `userInactivated` (FR-008).
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum

TICKET_BYTES = 32
TICKET_TTL = timedelta(seconds=60)


class CloseReason(StrEnum):
    """Motivo do `connection.closing` (contrato WebSocket do Chat)."""

    EXPIRED = "expired"
    USER_INACTIVATED = "userInactivated"


@dataclass(frozen=True, slots=True)
class IssuedTicket:
    """Ticket emitido: o valor bruto vai so na resposta; o banco recebe o hash."""

    # Fora do `repr`, para o valor nunca aparecer num log ou numa mensagem de erro.
    value: str = field(repr=False)
    ticket_hash: str = field(repr=False)
    expires_at: datetime
    connection_expires_at: datetime


@dataclass(frozen=True, slots=True)
class TicketGrant:
    """O que o ticket usado na abertura concede: de quem e a conexao e ate quando vale."""

    user_id: str
    session_id: str
    connection_expires_at: datetime
    # SPEC-027 (ADR-062, item 2): se quem pediu o ticket tinha
    # `chat.restrictedProfiles.contact`. Padrao `False`, o lado seguro.
    can_contact_restricted: bool = False


def hash_ticket(value: str) -> str:
    """SHA-256 do ticket, em hexadecimal: o unico registro do ticket no banco."""

    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def issue_ticket(now: datetime, connection_expires_at: datetime) -> IssuedTicket:
    """Gera o ticket com validade de 60 segundos a partir de `now`."""

    value = secrets.token_urlsafe(TICKET_BYTES)
    return IssuedTicket(
        value=value,
        ticket_hash=hash_ticket(value),
        expires_at=now + TICKET_TTL,
        connection_expires_at=connection_expires_at,
    )


def is_ticket_valid(expires_at: datetime, used_at: datetime | None, now: datetime) -> bool:
    """Ticket ainda nao usado e dentro dos 60 segundos."""

    return used_at is None and now < expires_at


def is_connection_expired(connection_expires_at: datetime, now: datetime) -> bool:
    """A conexao vence no `exp` do access token usado no pedido do ticket."""

    return now >= connection_expires_at
