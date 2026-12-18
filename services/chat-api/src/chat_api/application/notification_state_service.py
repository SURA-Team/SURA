"""Total de não lidas e silêncio das conversas (SPEC-028, T012 e T020; pesquisa R1 a R3;
decisões D1 a D3; `getChatUnreadSummary`, `muteConversation` e `unmuteConversation`).

- O total soma o `unreadCount` das conversas de que o colaborador participa hoje, sem as
  silenciadas e sem as que estão em Solicitações ou em Arquivadas (SPEC-023). O número
  da aba Solicitações continua sendo o `pendingCount` da SPEC-023.
- Só quem participa da conversa hoje silencia ou tira o silêncio; para os demais, a
  mesma resposta da conversa inexistente (HTTP 404 `CONVERSATION_NOT_FOUND`).
- Silenciar grava ou substitui o silêncio do período vigente, com o prazo pelo relógio
  do banco, e envia o aviso `notificationState` na mesma transação: os aparelhos da
  pessoa recebem `notificationState.updated` depois do commit (FR-008, cenário 3.7).
  Tirar o silêncio que não valia responde igual, sem aviso.
- `load_notification_state` monta o estado que vai no evento: o contador da conversa, a
  marca de leitura, o silêncio vigente e o total.
"""

from __future__ import annotations

from dataclasses import dataclass

from chat_api.application.errors import ConversationNotFoundError
from chat_api.application.ports.repositories import Repositories, UnitOfWork
from chat_api.domain.mute import ConversationMute, MuteDuration
from chat_api.domain.permissions import Principal


@dataclass(frozen=True, slots=True)
class NotificationState:
    """Dados de `notificationState.updated` para um colaborador e uma conversa."""

    conversation_id: str
    unread_count: int
    last_read_seq: int
    mute: ConversationMute | None
    unread_total: int


def unread_count(last_seq: int, last_read_seq: int) -> int:
    """`unreadCount` do período vigente: `lastSeq` menos o último `seq` visto, nunca
    negativo (pesquisa R2)."""

    return max(last_seq - last_read_seq, 0)


def load_notification_state(
    repos: Repositories, user_id: str, conversation_id: str
) -> NotificationState | None:
    """O estado de agora, na transação recebida; `None` para quem não participa mais."""

    conversation = repos.conversations.get(conversation_id)
    participation = (
        repos.conversations.get_current_participation(conversation_id, user_id)
        if conversation is not None
        else None
    )
    if conversation is None or participation is None:
        return None
    return NotificationState(
        conversation_id=conversation.id,
        unread_count=unread_count(conversation.last_seq, participation.last_read_seq),
        last_read_seq=participation.last_read_seq,
        mute=repos.mutes.current_for(user_id, [conversation.id]).get(conversation.id),
        unread_total=repos.mutes.unread_total(user_id),
    )


class NotificationStateService:
    def __init__(self, unit_of_work: UnitOfWork) -> None:
        self._unit_of_work = unit_of_work

    def unread_total(self, principal: Principal) -> int:
        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            return repos.mutes.unread_total(user_id)

    def mute(
        self,
        principal: Principal,
        conversation_id: str,
        duration: MuteDuration,
        *,
        correlation_id: str | None = None,
    ) -> ConversationMute:
        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            _require_current(repos, conversation_id, user_id)
            mute = repos.mutes.save(conversation_id, user_id, duration)
            if mute is None:
                raise ConversationNotFoundError
            repos.notifier.notify_notification_state(user_id, conversation_id, correlation_id)
        return mute

    def unmute(
        self,
        principal: Principal,
        conversation_id: str,
        *,
        correlation_id: str | None = None,
    ) -> None:
        user_id = _user_id(principal)
        with self._unit_of_work() as repos:
            _require_current(repos, conversation_id, user_id)
            # A conversa que não estava silenciada responde igual, sem mudança nem aviso.
            if repos.mutes.delete(conversation_id, user_id):
                repos.notifier.notify_notification_state(
                    user_id, conversation_id, correlation_id
                )


def _require_current(repos: Repositories, conversation_id: str, user_id: str) -> None:
    if (
        repos.conversations.get(conversation_id) is None
        or repos.conversations.get_current_participation(conversation_id, user_id) is None
    ):
        raise ConversationNotFoundError


def _user_id(principal: Principal) -> str:
    # `get_principal` já recusa o token sem `sub` com 401.
    assert principal.user_id is not None
    return principal.user_id
