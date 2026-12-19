"""Quem recebe o aviso de uma mensagem nova e com que tipo (SPEC-028, pesquisa R4 e R5;
decisões D5 a D8).

Para cada participante vigente menos o autor:

| Situação de quem recebe | Tipo |
| --- | --- |
| Solicitação já aberta ou arquivada (`requestQuiet`) | Nenhum |
| Solicitação nova (`requestOpened`) | `chat.request`, mesmo silenciada |
| Mencionado | `chat.mention`, mesmo silenciada |
| @todos | `chat.everyoneMention`, mesmo silenciada |
| Silenciada, sem menção nem @todos | Nenhum |
| Demais | `chat.message`, com `pendingCount` = não lidas |

A resposta em thread (SPEC-030, N7) só avisa a plateia dela: o autor da raiz, quem já
respondeu e os mencionados, vigentes. Quem está fora da plateia não recebe nada; dentro
dela, a tabela acima vale igual. O @todos na thread chama todos os participantes, como
fora dela (decisão da Bianca, 2026-12-19). Quem está inativo e o aparelho sem
registro são filtrados pelo Serviço de Notificações.

O evento leva só identificadores, o tipo e o nome da conversa: nunca o texto da mensagem
nem o nome de um anexo (FR-003). `itemId` é a conversa; a mensagem comum agrupa por
conversa e as demais por mensagem (D7). Acima de 500 destinatários, o evento é dividido,
com `eventKey` `<messageId>:<tipo>:<parte>` (R4).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from chat_api.domain.conversation import (
    ChannelKind,
    ConversationShape,
    ConversationType,
)
from chat_api.domain.conversation_request import RequestEffect

# Limite de destinatários de um evento (`NotificationEvent.recipients` do contrato).
MAX_RECIPIENTS_PER_EVENT = 500
# Nome do canal geral no aviso (pesquisa R5; DEC-017 q5).
GENERAL_CHANNEL_NAME = "Rede Andrade — Geral"


class ChatNotificationType(StrEnum):
    """Tipos do Chat no catálogo do Serviço de Notificações (D6)."""

    MESSAGE = "chat.message"
    MENTION = "chat.mention"
    EVERYONE_MENTION = "chat.everyoneMention"
    REQUEST = "chat.request"


@dataclass(frozen=True, slots=True)
class RecipientFacts:
    """Um participante vigente: as não lidas dele e se o silêncio vale agora."""

    user_id: str
    unread_count: int
    muted: bool


@dataclass(frozen=True, slots=True)
class MessageFacts:
    """A mensagem recém-gravada e a conversa, sem o texto."""

    message_id: str
    conversation_id: str
    conversation_type: ConversationType
    conversation_name: str | None
    author_id: str
    occurred_at: datetime
    # Efeito do envio sobre quem recebe, na conversa 1 pra 1 (SPEC-023, R11).
    request_effect: RequestEffect = RequestEffect.NONE
    # SPEC-030 (T041): menções conferidas no envio; a menção fura o silêncio.
    mentioned_user_ids: frozenset[str] = frozenset()
    mentions_everyone: bool = False
    # SPEC-030 (N7): a plateia da resposta em thread; `None` fora da thread.
    thread_audience_user_ids: frozenset[str] | None = None


@dataclass(frozen=True, slots=True)
class PlannedNotification:
    """Um `NotificationEvent` pronto, com até 500 destinatários.

    `recipients` traz o identificador e o `pendingCount`, só em `chat.message`.
    """

    event_key: str
    type: ChatNotificationType
    occurred_at: datetime
    item_id: str
    actor_id: str
    recipients: tuple[tuple[str, int | None], ...]
    group_key: str | None = None
    params: Mapping[str, str] = field(default_factory=dict)


def notification_type_for(
    recipient: RecipientFacts,
    *,
    request_effect: RequestEffect,
    mentioned: bool,
    mentions_everyone: bool,
) -> ChatNotificationType | None:
    """A linha da tabela de R5 que vale para quem recebe; `None` é sem aviso."""

    if request_effect is RequestEffect.REQUEST_QUIET:
        return None
    if request_effect is RequestEffect.REQUEST_OPENED:
        return ChatNotificationType.REQUEST
    if mentioned:
        return ChatNotificationType.MENTION
    if mentions_everyone:
        return ChatNotificationType.EVERYONE_MENTION
    if recipient.muted:
        return None
    return ChatNotificationType.MESSAGE


def conversation_name(shape: ConversationShape, property_name: str | None) -> str | None:
    """Nome da conversa no aviso: o gravado no grupo e no canal manual, o da propriedade
    no canal dela (sem resposta, nenhum), o fixo do canal geral; nenhum na 1 pra 1."""

    if shape.type is ConversationType.DIRECT:
        return None
    if shape.channel_kind is ChannelKind.GENERAL:
        return GENERAL_CHANNEL_NAME
    if shape.channel_kind is ChannelKind.PROPERTY:
        return property_name or None
    return shape.name


def plan_notifications(
    facts: MessageFacts, recipients: Sequence[RecipientFacts]
) -> list[PlannedNotification]:
    """Os eventos da mensagem: um por tipo e por parte de até 500 destinatários."""

    by_type: dict[ChatNotificationType, list[tuple[str, int | None]]] = {}
    seen: set[str] = set()
    for recipient in recipients:
        if recipient.user_id == facts.author_id or recipient.user_id in seen:
            continue
        if (
            facts.thread_audience_user_ids is not None
            and not facts.mentions_everyone
            and recipient.user_id not in facts.thread_audience_user_ids
        ):
            continue
        seen.add(recipient.user_id)
        notification_type = notification_type_for(
            recipient,
            request_effect=facts.request_effect,
            mentioned=recipient.user_id in facts.mentioned_user_ids,
            mentions_everyone=facts.mentions_everyone,
        )
        if notification_type is None:
            continue
        pending = (
            max(recipient.unread_count, 1)
            if notification_type is ChatNotificationType.MESSAGE
            else None
        )
        by_type.setdefault(notification_type, []).append((recipient.user_id, pending))

    planned: list[PlannedNotification] = []
    for notification_type in ChatNotificationType:
        targets = by_type.get(notification_type)
        if not targets:
            continue
        params = _params(facts, notification_type)
        group_key = None if notification_type is ChatNotificationType.MESSAGE else facts.message_id
        for index in range(0, len(targets), MAX_RECIPIENTS_PER_EVENT):
            part = index // MAX_RECIPIENTS_PER_EVENT + 1
            planned.append(
                PlannedNotification(
                    event_key=f"{facts.message_id}:{notification_type.value}:{part}",
                    type=notification_type,
                    occurred_at=facts.occurred_at,
                    item_id=facts.conversation_id,
                    actor_id=facts.author_id,
                    recipients=tuple(targets[index : index + MAX_RECIPIENTS_PER_EVENT]),
                    group_key=group_key,
                    params=params,
                )
            )
    return planned


def _params(facts: MessageFacts, notification_type: ChatNotificationType) -> dict[str, str]:
    """`conversationType` e `conversationName`; a solicitação não leva nenhum."""

    if notification_type is ChatNotificationType.REQUEST:
        return {}
    params = {"conversationType": facts.conversation_type.value}
    if facts.conversation_name:
        params["conversationName"] = facts.conversation_name
    return params
