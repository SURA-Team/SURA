"""Portas dos repositorios do Chat.

Os repositorios recebem a mesma sessao de banco, e quem orquestra (o caso de uso) abre e
fecha a transacao: a mudanca de participacao e o item do historico sao gravados juntos
(ADR-029). O historico nunca e alterado nem excluido.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from chat_api.domain.conversation import (
    Conversation,
    ConversationShape,
    ParticipantRole,
)
from chat_api.domain.history import HistoryEntry
from chat_api.domain.member import MemberState
from chat_api.domain.participation import LeftReason, Participation


@dataclass(frozen=True, slots=True)
class CurrentParticipation:
    """Participacao vigente de um colaborador, com a conversa a que pertence."""

    conversation: Conversation
    participation: Participation


class MemberRepository(Protocol):
    """Situacao e lotacao copiadas do Servico de Usuarios (`chat_members`)."""

    def get(self, user_id: str) -> MemberState | None: ...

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

    def create(self, shape: ConversationShape, created_by: str | None, at: datetime) -> Conversation:
        ...

    def list_participations(self, conversation_id: str) -> list[Participation]:
        """Todos os periodos da conversa, vigentes e encerrados."""
        ...

    def list_current_participations(self, conversation_id: str) -> list[Participation]: ...

    def get_current_participation(
        self, conversation_id: str, user_id: str
    ) -> Participation | None: ...

    def list_current_for_user(self, user_id: str) -> list[CurrentParticipation]: ...

    def open_participation(self, conversation_id: str, participation: Participation) -> bool:
        """Abre o periodo; devolve False se o colaborador ja tinha um periodo vigente."""
        ...

    def close_participation(
        self,
        conversation_id: str,
        user_id: str,
        at: datetime,
        reason: LeftReason,
        removed_by: str | None = None,
    ) -> bool:
        """Encerra o periodo vigente; devolve False se nao havia um."""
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
