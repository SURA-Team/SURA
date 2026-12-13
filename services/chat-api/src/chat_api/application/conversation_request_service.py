"""Aceitar, arquivar e excluir uma solicitacao (SPEC-023, historia 1; pesquisa R5).

- So na conversa 1 pra 1 de que o colaborador participa hoje: quem nao participa recebe
  404, como a conversa inexistente (ADR-019, revisao de 2026-12-01); grupo e canal, 409
  `CONVERSATION_ACTION_NOT_ALLOWED`.
- A transicao e a do dominio (`conversation_request.apply_action`): repetir a acao no
  estado de destino responde com sucesso, sem mudanca; arquivar ou excluir uma conversa
  ja aceita, 409.
- A participacao de quem age e lida com trava da linha, na mesma transacao da gravacao,
  para nao perder a transicao de um envio simultaneo.
- Quem enviou nao e avisado; nada vai ao historico da conversa nem e apagado (FR-004,
  DEC-007 q1). Cada acao que muda o estado gera um evento de log com a correlacao, sem
  texto (R12).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Protocol

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
)
from chat_api.application.member_sync_service import utc_now
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.domain.conversation import ConversationType
from chat_api.domain.conversation_request import (
    RequestAction,
    RequestActionNotAllowedError,
    apply_action,
)
from chat_api.domain.permissions import Principal

# Eventos de log de cada acao (pesquisa R12).
LOG_EVENTS: dict[RequestAction, str] = {
    RequestAction.ACCEPT: "chat_request_accepted",
    RequestAction.ARCHIVE: "chat_request_archived",
    RequestAction.DELETE: "chat_request_deleted",
}


class RequestEventLog(Protocol):
    def event(
        self,
        event_type: str,
        *,
        correlation_id: str | None,
        conversation_id: str,
        user_id: str,
    ) -> None: ...


class ConversationRequestService:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        log: RequestEventLog,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._log = log
        self._clock = clock

    def accept(
        self, principal: Principal, conversation_id: str, *, correlation_id: str | None
    ) -> None:
        self._apply(principal, conversation_id, RequestAction.ACCEPT, correlation_id)

    def archive(
        self, principal: Principal, conversation_id: str, *, correlation_id: str | None
    ) -> None:
        self._apply(principal, conversation_id, RequestAction.ARCHIVE, correlation_id)

    def delete(
        self, principal: Principal, conversation_id: str, *, correlation_id: str | None
    ) -> None:
        self._apply(principal, conversation_id, RequestAction.DELETE, correlation_id)

    def _apply(
        self,
        principal: Principal,
        conversation_id: str,
        action: RequestAction,
        correlation_id: str | None,
    ) -> None:
        user_id = principal.user_id
        assert user_id is not None
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            participation = (
                repos.conversations.lock_current_participation(conversation_id, user_id)
                if conversation is not None
                else None
            )
            if conversation is None or participation is None:
                raise ConversationNotFoundError
            state = participation.request_state
            if conversation.shape.type is not ConversationType.DIRECT or state is None:
                raise ConversationActionNotAllowedError
            try:
                outcome = apply_action(state, action)
            except RequestActionNotAllowedError as exc:
                raise ConversationActionNotAllowedError from exc
            if outcome.changed:
                repos.conversations.save_request_state(
                    conversation_id, user_id, outcome.state, self._clock()
                )
        if outcome.changed:
            self._log.event(
                LOG_EVENTS[action],
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                user_id=user_id,
            )
