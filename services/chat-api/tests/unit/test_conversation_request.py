"""Estados e transicoes da solicitacao e o efeito do envio (SPEC-023, T016).

Tabela de transicoes e `request_effect` do modelo de dados da spec; pesquisa R5, R6 e R11.
"""

from __future__ import annotations

import pytest

from chat_api.domain.conversation_request import (
    COUNTERPART_INITIAL_STATUS,
    OPENER_INITIAL_STATUS,
    RequestAction,
    RequestActionNotAllowedError,
    RequestEffect,
    RequestState,
    RequestStatus,
    apply_action,
    on_message_sent,
)

ACCEPTED = RequestStatus.ACCEPTED
PENDING = RequestStatus.PENDING
ARCHIVED = RequestStatus.ARCHIVED
DELETED = RequestStatus.DELETED


def test_quem_abre_fica_aceito_e_o_colega_em_solicitacoes() -> None:
    assert OPENER_INITIAL_STATUS is ACCEPTED
    assert COUNTERPART_INITIAL_STATUS is PENDING


# Acoes de quem recebe.


@pytest.mark.parametrize(
    ("start", "action", "end"),
    [
        (PENDING, RequestAction.ACCEPT, ACCEPTED),
        (ARCHIVED, RequestAction.ACCEPT, ACCEPTED),
        (DELETED, RequestAction.ACCEPT, ACCEPTED),
        (PENDING, RequestAction.ARCHIVE, ARCHIVED),
        (DELETED, RequestAction.ARCHIVE, ARCHIVED),
        (PENDING, RequestAction.DELETE, DELETED),
        (ARCHIVED, RequestAction.DELETE, DELETED),
    ],
)
def test_transicoes_das_acoes(
    start: RequestStatus, action: RequestAction, end: RequestStatus
) -> None:
    outcome = apply_action(RequestState(start, first_seq=7), action)

    assert outcome.changed is True
    # A solicitacao continua a mesma: `first_seq` nao muda.
    assert outcome.state == RequestState(end, first_seq=7)


@pytest.mark.parametrize(
    ("status", "action"),
    [
        (ACCEPTED, RequestAction.ACCEPT),
        (ARCHIVED, RequestAction.ARCHIVE),
        (DELETED, RequestAction.DELETE),
    ],
)
def test_repetir_a_acao_no_destino_e_idempotente(
    status: RequestStatus, action: RequestAction
) -> None:
    state = RequestState(status, first_seq=3)

    assert apply_action(state, action).changed is False
    assert apply_action(state, action).state == state


@pytest.mark.parametrize("action", [RequestAction.ARCHIVE, RequestAction.DELETE])
def test_arquivar_ou_excluir_conversa_aceita_e_recusado(action: RequestAction) -> None:
    with pytest.raises(RequestActionNotAllowedError):
        apply_action(RequestState(ACCEPTED), action)


# Envio de mensagem.


def test_primeira_mensagem_abre_a_solicitacao() -> None:
    transition = on_message_sent(RequestState(ACCEPTED), RequestState(PENDING), seq=1)

    assert transition.recipient == RequestState(PENDING, first_seq=1)
    assert transition.effect is RequestEffect.REQUEST_OPENED
    assert transition.recipient_changed is True
    assert transition.sender_changed is False


def test_mensagens_seguintes_ficam_quietas() -> None:
    transition = on_message_sent(
        RequestState(ACCEPTED), RequestState(PENDING, first_seq=1), seq=2
    )

    assert transition.recipient == RequestState(PENDING, first_seq=1)
    assert transition.effect is RequestEffect.REQUEST_QUIET
    assert transition.recipient_changed is False


def test_mensagem_do_colega_reabre_a_excluida() -> None:
    transition = on_message_sent(
        RequestState(ACCEPTED), RequestState(DELETED, first_seq=1), seq=9
    )

    assert transition.recipient == RequestState(PENDING, first_seq=9)
    assert transition.effect is RequestEffect.REQUEST_OPENED


def test_mensagem_para_arquivada_continua_arquivada_e_quieta() -> None:
    transition = on_message_sent(
        RequestState(ACCEPTED), RequestState(ARCHIVED, first_seq=1), seq=5
    )

    assert transition.recipient == RequestState(ARCHIVED, first_seq=1)
    assert transition.effect is RequestEffect.REQUEST_QUIET


def test_conversa_aceita_nao_tem_efeito() -> None:
    transition = on_message_sent(RequestState(ACCEPTED), RequestState(ACCEPTED), seq=5)

    assert transition.effect is RequestEffect.NONE
    assert transition.recipient_changed is False
    assert transition.sender_changed is False


@pytest.mark.parametrize("status", [PENDING, ARCHIVED, DELETED])
def test_responder_e_aceitar(status: RequestStatus) -> None:
    transition = on_message_sent(
        RequestState(status, first_seq=1), RequestState(ACCEPTED), seq=2
    )

    assert transition.sender == RequestState(ACCEPTED, first_seq=1)
    assert transition.sender_changed is True


def test_primeiras_mensagens_simultaneas_ficam_aceitas_para_os_dois() -> None:
    # A abriu e enviou; B, ainda em `pending`, enviou tambem (pesquisa R6).
    first = on_message_sent(RequestState(ACCEPTED), RequestState(PENDING), seq=1)
    second = on_message_sent(first.recipient, first.sender, seq=2)

    assert second.sender.status is ACCEPTED
    assert second.recipient.status is ACCEPTED
