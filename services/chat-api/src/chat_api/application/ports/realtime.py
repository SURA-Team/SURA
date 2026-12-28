"""Portas da conexao em tempo real do Chat (SPEC-024, pesquisa R2, R5 e R12).

- `RealtimeNotifier`: o aviso entre as instancias, enviado na transacao que o origina.
- `ConnectionRegistry`: as conexoes WebSocket que esta instancia aceitou, na memoria
  dela. Nada disso vai ao banco: so a instancia que mantem o socket escreve nele.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol


class RealtimeNotifier(Protocol):
    """Aviso entre as instancias do chat-api, enviado na transacao que o origina.

    So chega as escutas depois do commit e nunca chega se a transacao for desfeita
    (pesquisa R2). Leva so identificadores, por causa do limite de 8.000 bytes.
    """

    def notify_message(
        self, conversation_id: str, message_id: str, correlation_id: str | None
    ) -> None: ...

    def notify_close_user(
        self, user_id: str, reason: str, correlation_id: str | None
    ) -> None: ...

    def notify_pinned_messages(
        self, conversation_id: str, correlation_id: str | None
    ) -> None:
        """As fixadas da conversa mudaram (SPEC-034, aviso `pinnedMessages`)."""
        ...

    def notify_message_updated(
        self, conversation_id: str, message_id: str, correlation_id: str | None
    ) -> None:
        """Aviso `messageUpdated` da edicao e da exclusao (SPEC-031, pesquisa R6)."""
        ...

    def notify_receipts(
        self,
        conversation_id: str,
        recipient_id: str,
        from_seq: int,
        to_seq: int,
        correlation_id: str | None,
    ) -> None:
        """Aviso `receipts`: recibos de `recipient_id` mudaram nas mensagens com `seq` de
        `from_seq` a `to_seq` (SPEC-025, data-model, "Aviso entre instancias")."""
        ...

    def notify_notification_state(
        self, user_id: str, conversation_id: str, correlation_id: str | None
    ) -> None:
        """Aviso `notificationState`: o contador ou o silencio da conversa mudou para
        `user_id` (SPEC-028, pesquisa R3)."""
        ...


    def notify_reactions(
        self,
        conversation_id: str,
        message_id: str,
        actor_user_id: str,
        emoji: str | None,
        correlation_id: str | None,
    ) -> None:
        """Aviso `reactionsUpdated` (SPEC-030, R2): quem mudou e o emoji que ficou, ou
        `None` ao retirar."""
        ...


    def notify_presence(self, user_id: str, correlation_id: str | None) -> None:
        """Aviso `presence`: a presenca de `user_id` pode ter mudado (SPEC-027, R4)."""
        ...


class UserConnectionCloser(Protocol):
    """Fecha, em todas as instancias, as conexoes de um colaborador (pesquisa R6)."""

    def close_user_connections(
        self, user_id: str, reason: str, correlation_id: str | None
    ) -> None: ...


class RealtimeLogPort(Protocol):
    """Log tecnico da distribuicao e dos avisos, sem texto de mensagem nem ticket."""

    def fanout(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        connections: int,
        failures: int,
        notice_type: str | None = None,
    ) -> None: ...

    def fanout_skipped(
        self, *, correlation_id: str | None, conversation_id: str, reason: str
    ) -> None: ...

    def close_user_failure(self, *, correlation_id: str | None, error_type: str) -> None: ...


class RealtimeSocket(Protocol):
    """O socket WebSocket aceito, do ponto de vista do registro."""

    async def send_json(self, data: dict[str, Any]) -> None: ...

    async def close(self, code: int = 1000) -> None: ...


@dataclass(eq=False, slots=True)
class RealtimeConnection:
    """Conexao aberta nesta instancia (modelo de dados da SPEC-024)."""

    connection_id: str
    user_id: str
    session_id: str
    expires_at: datetime
    socket: RealtimeSocket = field(repr=False)
    correlation_id: str | None = None
    # SPEC-027 (data-model, "Assinatura de presenca"): a permissao de quem recebe, do
    # ticket (ADR-062, item 2), e o ultimo estado enviado de cada colega assinado.
    can_contact_restricted: bool = False
    presence_sent: dict[str, str] = field(default_factory=dict, repr=False)


@dataclass(frozen=True, slots=True)
class DeliveryResult:
    """Quantas conexoes receberam o evento e quantas falharam (e foram fechadas)."""

    delivered: int
    failed: int


class ConnectionRegistry(Protocol):
    """Conexoes abertas desta instancia, por usuario."""

    def register(self, connection: RealtimeConnection) -> None: ...

    def unregister(self, connection: RealtimeConnection) -> None: ...

    def user_ids_with_open_connections(self, now: datetime) -> set[str]:
        """Usuarios com pelo menos uma conexao aberta e nao vencida."""
        ...

    def open_connections_for(
        self, user_ids: Sequence[str], now: datetime
    ) -> list[RealtimeConnection]: ...

    async def deliver(
        self, deliveries: Sequence[tuple[RealtimeConnection, dict[str, Any]]]
    ) -> DeliveryResult:
        """Envia cada evento a sua conexao, em paralelo; a que falha e fechada e sai."""
        ...

    async def close_user(self, user_id: str, reason: str) -> int:
        """Fecha as conexoes do usuario com `connection.closing`; devolve quantas."""
        ...

    async def close_expired(self, now: datetime) -> int:
        """Fecha as conexoes vencidas com `connection.closing` `expired`."""
        ...
