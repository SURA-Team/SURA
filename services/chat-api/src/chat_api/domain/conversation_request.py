"""Estado da conversa 1 pra 1 para cada participante: Solicitacoes (SPEC-023).

Regras puras, sem banco nem HTTP, conforme o modelo de dados da spec
(`conversation_participants.request_status` e `.request_first_seq`) e a pesquisa, R4 a
R6 e R11. Grupos e canais nao tem estado e nunca passam por Solicitacoes (FR-002).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class RequestStatus(StrEnum):
    """Estado da conversa para o participante (`RequestStatus` do contrato)."""

    # Na lista principal.
    ACCEPTED = "accepted"
    # Em Solicitacoes.
    PENDING = "pending"
    # Em Solicitacoes Arquivadas.
    ARCHIVED = "archived"
    # Saiu da caixa de quem recebeu; nada e apagado (DEC-007 q1).
    DELETED = "deleted"


class RequestAction(StrEnum):
    ACCEPT = "accept"
    ARCHIVE = "archive"
    DELETE = "delete"


class RequestEffect(StrEnum):
    """Efeito do envio sobre quem recebe, para o push da SPEC-028 (pesquisa R11)."""

    # A mensagem abriu uma solicitacao: push "Nova solicitacao de conversa de X".
    REQUEST_OPENED = "requestOpened"
    # A solicitacao ja estava aberta ou arquivada: sem push.
    REQUEST_QUIET = "requestQuiet"
    # Conversa aceita (ou grupo e canal): segue a regra geral da SPEC-028.
    NONE = "none"


class RequestActionNotAllowedError(ValueError):
    """Arquivar ou excluir uma conversa ja aceita (HTTP 409, pesquisa R5)."""


# Estado inicial na criacao da conversa 1 pra 1 (DEC-015 q3, FR-001).
OPENER_INITIAL_STATUS = RequestStatus.ACCEPTED
COUNTERPART_INITIAL_STATUS = RequestStatus.PENDING

# Estados a partir dos quais cada acao e aceita; o estado de destino e sempre aceito,
# sem mudanca (idempotencia, R5).
_ACTION_TARGET: dict[RequestAction, RequestStatus] = {
    RequestAction.ACCEPT: RequestStatus.ACCEPTED,
    RequestAction.ARCHIVE: RequestStatus.ARCHIVED,
    RequestAction.DELETE: RequestStatus.DELETED,
}


@dataclass(frozen=True, slots=True)
class RequestState:
    """O estado de um participante numa conversa 1 pra 1."""

    status: RequestStatus
    # `seq` da primeira mensagem da solicitacao atual; vazio ate ela chegar.
    first_seq: int | None = None

    @property
    def is_request(self) -> bool:
        """Fora da lista principal: em Solicitacoes, Arquivadas ou excluida."""

        return self.status is not RequestStatus.ACCEPTED


@dataclass(frozen=True, slots=True)
class ActionOutcome:
    """Resultado de aceitar, arquivar ou excluir."""

    state: RequestState
    # Falso quando a acao repete o estado atual (idempotente).
    changed: bool


def apply_action(current: RequestState, action: RequestAction) -> ActionOutcome:
    """Aceitar, arquivar ou excluir a solicitacao, pela tabela de transicoes.

    - aceitar vale de qualquer estado; com `accepted`, sem mudanca;
    - arquivar vale de `pending` e `deleted`; excluir, de `pending` e `archived`;
    - arquivar ou excluir com `accepted` lanca `RequestActionNotAllowedError`;
    - repetir a acao no estado de destino responde sem mudanca.

    `first_seq` e preservado: a solicitacao continua a mesma ate reabrir.
    """

    target = _ACTION_TARGET[action]
    if current.status is target:
        return ActionOutcome(current, changed=False)
    if action is not RequestAction.ACCEPT and current.status is RequestStatus.ACCEPTED:
        raise RequestActionNotAllowedError(action.value)

    return ActionOutcome(RequestState(target, current.first_seq), changed=True)


@dataclass(frozen=True, slots=True)
class SendTransition:
    """Estados dos dois lados depois de uma mensagem e o efeito para quem recebe."""

    sender: RequestState
    recipient: RequestState
    effect: RequestEffect
    # O que mudou e precisa ser gravado.
    sender_changed: bool
    recipient_changed: bool


def on_message_sent(
    sender: RequestState, recipient: RequestState, seq: int
) -> SendTransition:
    """Transicoes do envio de uma mensagem de `seq` na conversa 1 pra 1 (R5, R6 e R11).

    - quem envia passa a `accepted`, qualquer que fosse: responder e aceitar (R6);
    - quem recebe, com `deleted`: volta a `pending`, com `first_seq` = `seq` (cenario 1.4);
    - quem recebe, com `pending` sem `first_seq`: continua `pending`, com `first_seq` =
      `seq` (a primeira mensagem da solicitacao);
    - quem recebe, com `pending` com `first_seq` ou `archived`: sem mudanca;
    - quem recebe, com `accepted`: sem mudanca.

    O efeito e `requestOpened` quando a mensagem abriu a solicitacao, `requestQuiet` quando
    ela ja estava aberta ou arquivada, e `none` na conversa aceita.
    """

    new_sender = (
        sender
        if sender.status is RequestStatus.ACCEPTED
        else RequestState(RequestStatus.ACCEPTED, sender.first_seq)
    )

    if recipient.status is RequestStatus.ACCEPTED:
        new_recipient, effect = recipient, RequestEffect.NONE
    elif recipient.status is RequestStatus.DELETED or (
        recipient.status is RequestStatus.PENDING and recipient.first_seq is None
    ):
        new_recipient = RequestState(RequestStatus.PENDING, seq)
        effect = RequestEffect.REQUEST_OPENED
    else:
        new_recipient, effect = recipient, RequestEffect.REQUEST_QUIET

    return SendTransition(
        sender=new_sender,
        recipient=new_recipient,
        effect=effect,
        sender_changed=new_sender != sender,
        recipient_changed=new_recipient != recipient,
    )
