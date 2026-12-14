"""Eventos de auditoria do Servico de Chat (ADR-008).

O evento registra usuario, acao, recurso, resultado, data e hora e identificador de
correlacao, conforme a secao 7 do HLD geral. Nunca recebe token, senha, nome, e-mail ou
telefone. O historico funcional da conversa e outra coisa e fica em
`conversation_history` (ADR-029; pesquisa da SPEC-022, R11).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class AuditCategory(str, Enum):
    """Categorias de auditoria do ADR-008 usadas por este servico."""

    REGISTRATION_CHANGES = "registration_changes"
    SECURITY = "security"


class AuditAction(str, Enum):
    """Acoes auditadas pelo Chat.

    As de grupos e canais seguem a pesquisa da SPEC-022 (R11).
    """

    # Acesso negado, na categoria `security`: o 401 e o 403 sao eventos distintos
    # (`RN-AUTH-28`, `RN-AUTH-29`).
    ACCESS_TOKEN_VALIDATION_FAILED = "AccessTokenValidationFailed"
    ACCESS_FORBIDDEN = "AccessForbidden"
    # Alteracoes de grupos, canais e participacao manual, na categoria "Alteracoes de
    # cadastro" (pesquisa R11). As entradas e saidas automaticas dos canais geral e da
    # propriedade ficam so no historico.
    CONVERSATION_CREATED = "ConversationCreated"
    PARTICIPANT_ADDED = "ConversationParticipantAdded"
    PARTICIPANT_REMOVED = "ConversationParticipantRemoved"
    PARTICIPANT_LEFT = "ConversationParticipantLeft"
    OWNER_CHANGED = "ConversationOwnerChanged"
    PUBLISHER_GRANTED = "ConversationPublisherGranted"
    PUBLISHER_REVOKED = "ConversationPublisherRevoked"
    # Edicao da mensagem pelo autor (SPEC-031, R7; ADR-059, item 7), na categoria
    # "Alteracoes de cadastro": so o fato, nunca o texto antigo nem o novo.
    CHAT_MESSAGE_EDITED = "ChatMessageEdited"
    # Exclusao da mensagem pelo autor (SPEC-031, T056; ADR-059, item 7), na mesma
    # categoria: quem excluiu, a mensagem, a conversa e a hora, nunca o texto.
    CHAT_MESSAGE_DELETED = "ChatMessageDeleted"
    # Remocao da mensagem de outra pessoa pela moderacao (SPEC-031, T069; ADR-063), na
    # mesma categoria: quem removeu, a mensagem, a conversa, `messageAuthorId` e a hora,
    # nunca o texto.
    CHAT_MESSAGE_REMOVED_BY_MODERATION = "ChatMessageRemovedByModeration"


@dataclass(frozen=True, slots=True)
class AuditEvent:
    """Evento de auditoria; por padrao, da categoria "Alteracoes de cadastro"."""

    event_id: str
    action: AuditAction
    resource_type: str
    resource_id: str
    user_id: str | None
    correlation_id: str | None
    success: bool = True
    category: AuditCategory = AuditCategory.REGISTRATION_CHANGES
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
