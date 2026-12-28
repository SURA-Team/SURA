"""Aceitar, arquivar e excluir uma solicitacao (SPEC-023, historia 1; pesquisa R5) e
autorizar a continuacao (historia 4; pesquisa R8).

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
- Autorizar a continuacao: so quem tem `chat.restrictedProfile.apply` (403 sem ela),
  so na conversa 1 pra 1 (409 no grupo e no canal), idempotente; grava
  `continuation_authorized_at` na participacao de quem autoriza, que nao volta a ficar
  vazia. O aceite feito por quem tem perfil restrito tambem a grava (cenario 4.6, decisao
  da PO de 2026-12-04).
- O aceite grava, na mesma transacao, a leitura do que ja estava na tela, com a hora do
  aceite (SPEC-025, T059; decisao D4): `ReceiptService.record_read_on_accept`.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Protocol

from chat_api.application.errors import (
    ConversationActionNotAllowedError,
    ConversationNotFoundError,
    PermissionDeniedError,
)
from chat_api.application.member_sync_service import utc_now
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.receipt_service import ReceiptService
from chat_api.domain.conversation import ConversationType
from chat_api.domain.conversation_request import (
    RequestAction,
    RequestActionNotAllowedError,
    apply_action,
)
from chat_api.domain.permissions import RESTRICTED_PROFILE_APPLY, Principal
from chat_api.domain.restricted_profile import flags_of, records_continuation

# Eventos de log de cada acao (pesquisa R12).
LOG_EVENTS: dict[RequestAction, str] = {
    RequestAction.ACCEPT: "chat_request_accepted",
    RequestAction.ARCHIVE: "chat_request_archived",
    RequestAction.DELETE: "chat_request_deleted",
}
CONTINUATION_AUTHORIZED_EVENT = "chat_continuation_authorized"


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
        *,
        receipts: ReceiptService | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._log = log
        self._clock = clock
        # SPEC-025: sem ele, o aceite nao grava a leitura escondida.
        self._receipts = receipts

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

    def authorize_continuation(
        self, principal: Principal, conversation_id: str, *, correlation_id: str | None
    ) -> None:
        """`authorizeConversationContinuation` (DEC-015 q5, cenario 4.4)."""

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
            if not flags_of(principal).restricted:
                raise PermissionDeniedError(RESTRICTED_PROFILE_APPLY)
            if conversation.shape.type is not ConversationType.DIRECT:
                raise ConversationActionNotAllowedError
            # Mesmo com o outro lado ja tendo a permissao, a autorizacao e gravada (R8).
            authorized = repos.conversations.authorize_continuation(
                conversation_id, user_id, self._clock()
            )
        if authorized:
            self._log.event(
                CONTINUATION_AUTHORIZED_EVENT,
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                user_id=user_id,
            )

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
                if action is RequestAction.ACCEPT and self._receipts is not None:
                    # SPEC-025 (T059, decisao D4): a leitura do que ja estava na tela.
                    self._receipts.record_read_on_accept(
                        repos,
                        conversation=conversation,
                        recipient_user_id=user_id,
                        correlation_id=correlation_id,
                    )
            # Quem aceita consente em conversar: com perfil restrito, autoriza a
            # continuacao (cenario 4.6).
            if action is RequestAction.ACCEPT and records_continuation(
                flags_of(principal), already_authorized=participation.authorized_continuation
            ):
                repos.conversations.authorize_continuation(
                    conversation_id, user_id, self._clock()
                )
        if outcome.changed:
            self._log.event(
                LOG_EVENTS[action],
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                user_id=user_id,
            )
