"""Portas dos repositorios do Chat.

Os repositorios recebem a mesma sessao de banco, e quem orquestra (o caso de uso) abre e
fecha a transacao: a mudanca de participacao e o item do historico sao gravados juntos
(ADR-029). O historico nunca e alterado nem excluido.
"""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from chat_api.application.ports.realtime import RealtimeNotifier
from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ParticipantRole,
)
from chat_api.domain.history import HistoryEntry
from chat_api.domain.member import MemberState
from chat_api.domain.message import Message
from chat_api.domain.message_window import MessageWindow, WindowMode
from chat_api.domain.participation import LeftReason, Participation, SeqRange
from chat_api.domain.realtime import IssuedTicket, TicketGrant


@dataclass(frozen=True, slots=True)
class CurrentParticipation:
    """Participacao vigente de um colaborador, com a conversa a que pertence."""

    conversation: Conversation
    participation: Participation


@dataclass(frozen=True, slots=True)
class ListedConversation:
    """Item da lista de conversas (SPEC-026, DEC-086 q1 e D9 do plano).

    `participation` e o periodo vigente ou, sem ele, o ultimo periodo encerrado.
    `activity_at` e o valor da ordem e do cursor: a `last_activity_at` da conversa para
    quem participa; para quem nao participa mais, a data da ultima mensagem visivel ou,
    sem ela, o `left_at` do ultimo periodo.
    """

    conversation: Conversation
    participation: Participation
    activity_at: datetime


@dataclass(frozen=True, slots=True)
class PropertyChannel:
    """Canal de propriedade e se o aviso de inativacao esta marcado (SPEC-026, R4)."""

    conversation_id: str
    property_id: str
    inactivated: bool


class MemberRepository(Protocol):
    """Situacao e lotacao copiadas do Servico de Usuarios (`chat_members`)."""

    def get(self, user_id: str) -> MemberState | None: ...

    def lock(self, user_id: str) -> None:
        """Serializa as mudancas do colaborador ate o fim da transacao."""
        ...

    def save(self, user_id: str, state: MemberState, updated_at: datetime) -> None: ...

    def list_active_user_ids(self) -> list[str]: ...


class ConversationRepository(Protocol):
    """Conversas e periodos de participacao (`conversations` e `conversation_participants`)."""

    def get(self, conversation_id: str) -> Conversation | None: ...

    def get_general_channel(self) -> Conversation: ...

    def get_property_channel(self, property_id: str) -> Conversation | None: ...

    def get_or_create_property_channel(self, property_id: str, at: datetime) -> Conversation:
        """Cria o canal da propriedade na primeira vez, sem duplicar sob concorrencia."""
        ...

    def get_direct(self, key: str) -> Conversation | None: ...

    def create_direct(
        self, key: str, created_by: str, at: datetime
    ) -> tuple[Conversation, bool]:
        """Cria a conversa do par sem duplicar; devolve a conversa e se foi criada agora."""
        ...

    def create(self, shape: ConversationShape, created_by: str | None, at: datetime) -> Conversation:
        ...

    def list_participations(self, conversation_id: str) -> list[Participation]:
        """Todos os periodos da conversa, vigentes e encerrados."""
        ...

    def list_current_participations(self, conversation_id: str) -> list[Participation]: ...

    def list_user_participations(
        self, conversation_id: str, user_id: str
    ) -> list[Participation]:
        """Todos os periodos de `user_id` na conversa, vigente e encerrados (SPEC-026)."""
        ...

    def get_current_participation(
        self, conversation_id: str, user_id: str
    ) -> Participation | None: ...

    def list_current_for_user(self, user_id: str) -> list[CurrentParticipation]: ...

    def list_visible_page(
        self, user_id: str, after: tuple[datetime, str] | None, limit: int
    ) -> list[ListedConversation]:
        """Conversas com periodo vigente e, pela DEC-086 q1, as de ultimo periodo
        encerrado, por `(activity_at, id)` decrescente; `after` e o cursor (D9)."""
        ...

    def current_participations_for(
        self, conversation_ids: list[str]
    ) -> dict[str, list[Participation]]: ...

    def user_participations_for(
        self, user_id: str, conversation_ids: list[str]
    ) -> dict[str, list[Participation]]:
        """Todos os periodos de `user_id` em varias conversas, por conversa (SPEC-026)."""
        ...

    def list_property_channels(self) -> list[PropertyChannel]:
        """Todos os canais de propriedade, para o passo da reconciliacao (SPEC-026, R4)."""
        ...

    def mark_property_inactivated(self, conversation_id: str, at: datetime) -> bool:
        """Grava `property_inactivated_at` se ainda nao estiver gravada; devolve se gravou."""
        ...

    def clear_property_inactivated(self, conversation_id: str) -> bool:
        """Limpa `property_inactivated_at`; devolve se havia valor."""
        ...

    def count_current(self, conversation_id: str) -> int: ...

    def get_current_owner(self, conversation_id: str) -> Participation | None:
        """Periodo vigente do dono do grupo ou do canal manual; None nos demais."""
        ...

    def lock_conversation(self, conversation_id: str) -> None:
        """Serializa as mudancas de participacao da conversa ate o fim da transacao."""
        ...

    def open_participation(self, conversation_id: str, participation: Participation) -> bool:
        """Abre o periodo; devolve False se o colaborador ja tinha um periodo vigente.

        Grava `joined_seq` com o `last_seq` da conversa: exige `lock_conversation` antes,
        na mesma transacao (SPEC-026, pesquisa R1).
        """
        ...

    def close_participation(
        self,
        conversation_id: str,
        user_id: str,
        at: datetime,
        reason: LeftReason,
        removed_by: str | None = None,
    ) -> bool:
        """Encerra o periodo vigente; devolve False se nao havia um.

        Grava `left_seq` com o `last_seq` da conversa: exige `lock_conversation` antes,
        na mesma transacao (SPEC-026, pesquisa R1).
        """
        ...

    def update_current_participation(
        self,
        conversation_id: str,
        user_id: str,
        *,
        role: ParticipantRole | None = None,
        can_publish: bool | None = None,
    ) -> bool: ...


class HistoryRepository(Protocol):
    """Historico funcional da conversa (`conversation_history`), so inclusao e leitura."""

    def append(self, conversation_id: str, entry: HistoryEntry) -> str: ...

    def list_for_conversation(self, conversation_id: str) -> Sequence[HistoryEntry]: ...

    def list_page(
        self,
        conversation_id: str,
        periods: Sequence[tuple[datetime, datetime | None]],
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> Sequence[Any]:
        """Itens (`id` e `entry`) dentro dos periodos, do mais recente; `after` e o cursor."""
        ...


@dataclass(frozen=True, slots=True)
class ConversationMessageFacts:
    """Ultima mensagem visivel e indicacao de nao lida de uma conversa (pesquisa R9)."""

    last_message: Message | None
    has_unread: bool


class MessageRepository(Protocol):
    """Mensagens (`messages`) e o ultimo `seq` visto (`last_read_seq`) - SPEC-024."""

    def find_by_client_id(self, author_user_id: str, client_message_id: str) -> Message | None:
        ...

    def append(
        self,
        conversation_id: str,
        author_user_id: str,
        client_message_id: str,
        body: str,
    ) -> tuple[Message, bool]:
        """Grava a mensagem com o proximo `seq` da conversa e a data e hora do servidor.

        Trava a conversa, atualiza `last_seq`, `last_message_at` e `last_activity_at` na
        mesma transacao. Se o mesmo autor ja gravou o mesmo `clientMessageId`, inclusive
        numa transacao concorrente, nada e gravado: devolve a mensagem existente e False.
        """
        ...

    def get(self, message_id: str) -> Message | None: ...

    def list_window(
        self,
        conversation_id: str,
        ranges: Sequence[SeqRange],
        mode: WindowMode,
        point: int | None,
        limit: int,
    ) -> MessageWindow[Message]:
        """Janela de mensagens dentro das faixas visiveis (SPEC-026, pesquisa R2).

        So mensagens com `seq` dentro de `ranges` (`visible_ranges`); sem faixa, nada. Os
        itens vem em ordem crescente de `seq`, com `hasMoreBefore` e `hasMoreAfter`.
        """
        ...

    def facts_for(
        self, user_id: str, periods: Sequence[tuple[str, Sequence[SeqRange], int]]
    ) -> dict[str, ConversationMessageFacts]:
        """Por conversa `(id, faixas visiveis, last_read_seq)` de `user_id`.

        A ultima mensagem e a ultima dentro das faixas; a nao lida so conta na faixa do
        periodo vigente (`up_to_seq` nulo), acima de `last_read_seq` (SPEC-026, R1).
        """
        ...

    def advance_read(self, conversation_id: str, user_id: str, last_read_seq: int) -> None:
        """Avanca o `last_read_seq` do periodo vigente, so para cima e ate o `last_seq`."""
        ...

    def retention_cutoff(self, retention_months: int) -> datetime:
        """Corte do expurgo: `now() - make_interval(months => retention_months)`, no banco.

        SPEC-026, pesquisa R7; o caso de uso fica em `application/message_purge.py`.
        """
        ...

    def lock_expired_batch(self, cutoff: datetime, limit: int) -> list[str]:
        """Ids de ate `limit` mensagens com `created_at < cutoff`, das mais antigas.

        As linhas ficam travadas ate o fim da transacao (`FOR UPDATE SKIP LOCKED`): outra
        execucao ao mesmo tempo pula as linhas travadas, sem esperar nem repetir.
        """
        ...

    def delete_messages(self, message_ids: Sequence[str]) -> int:
        """Apaga as mensagens pelos ids e devolve quantas foram apagadas."""
        ...


class RealtimeRepository(Protocol):
    """Tickets da conexao em tempo real (`realtime_tickets`) e destinatarios - SPEC-024."""

    def save_ticket(self, ticket: IssuedTicket, user_id: str, session_id: str) -> None: ...

    def use_ticket(self, ticket_hash: str) -> TicketGrant | None:
        """Usa o ticket de forma atomica: so uma vez e dentro da validade."""
        ...

    def current_participants_among(
        self, conversation_id: str, user_ids: Sequence[str]
    ) -> set[str]:
        """Quem, entre `user_ids`, tem periodo vigente na conversa."""
        ...

    def delete_expired_tickets(self) -> int: ...


@dataclass(frozen=True, slots=True)
class Repositories:
    """Os repositorios de uma transacao."""

    members: MemberRepository
    conversations: ConversationRepository
    history: HistoryRepository
    messages: MessageRepository
    realtime: RealtimeRepository
    notifier: RealtimeNotifier


class UnitOfWork(Protocol):
    """Abre uma transacao: tudo o que for gravado nela entra junto ou nada entra."""

    def __call__(self) -> AbstractContextManager[Repositories]: ...
