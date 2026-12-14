"""Regras puras da edicao (SPEC-031, T023) e da exclusao pelo autor (T048); pesquisa R3
e R4, plano, N3 e N4.

Cenarios 1.3 e 1.4, os casos de borda do minuto 14 salvo no 16, das varias edicoes e da
figurinha e do anexo. O instante do pedido vem do relogio do banco no caso de uso; aqui e
recebido pronto.
"""

from __future__ import annotations

import inspect
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.conversation import SendRefusal
from chat_api.domain.message import (
    EDITABLE_KINDS,
    DeleteRefusal,
    DeletionReason,
    EditRefusal,
    Message,
    MessageKind,
    author_delete_refusal,
    change_deadline,
    edit_refusal,
    within_change_window,
)

WINDOW = 900
SENT_AT = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
DEADLINE = SENT_AT + timedelta(seconds=WINDOW)
MICROSECOND = timedelta(microseconds=1)


def _message(**changes: object) -> Message:
    message = Message(
        id="msg-1",
        conversation_id="conv-1",
        seq=1,
        author_user_id="u-1",
        client_message_id="3f1c2b7e-8a4d-4c55-9a51-7d2f0e6b1a90",
        body="Bom dia",
        created_at=SENT_AT,
    )
    return replace(message, **changes)  # type: ignore[arg-type]


def _refusal(
    message: Message,
    *,
    editor: str = "u-1",
    now: datetime = SENT_AT + timedelta(minutes=5),
    publish_refusal: SendRefusal | None = None,
    **kwargs: object,
) -> EditRefusal | None:
    return edit_refusal(
        message,
        editor_user_id=editor,
        now=now,
        edit_window_seconds=WINDOW,
        publish_refusal=publish_refusal,
        **kwargs,  # type: ignore[arg-type]
    )


def test_o_autor_edita_dentro_do_prazo() -> None:
    assert _refusal(_message()) is None


def test_cenario_1_4_mensagem_de_outra_pessoa_e_recusada() -> None:
    assert _refusal(_message(), editor="u-2") is EditRefusal.NOT_AUTHOR


@pytest.mark.parametrize(
    "reason", [DeletionReason.AUTHOR, DeletionReason.MODERATION], ids=["apagada", "removida"]
)
def test_mensagem_excluida_nao_e_editada_e_responde_como_inexistente(
    reason: DeletionReason,
) -> None:
    deleted = _message(
        deleted_at=SENT_AT + timedelta(minutes=1),
        deleted_by_user_id="u-1",
        deletion_reason=reason,
    )

    # D-031-1: 404 `MESSAGE_NOT_FOUND`, antes de qualquer outra conferencia, inclusive
    # para quem nao e o autor.
    assert _refusal(deleted) is EditRefusal.MESSAGE_NOT_FOUND
    assert _refusal(deleted, editor="u-2") is EditRefusal.MESSAGE_NOT_FOUND


def test_cenario_1_3_o_instante_igual_ao_limite_vale_e_um_microssegundo_depois_nao() -> None:
    message = _message()

    assert change_deadline(message, WINDOW) == DEADLINE
    assert _refusal(message, now=DEADLINE) is None
    assert _refusal(message, now=DEADLINE + MICROSECOND) is EditRefusal.WINDOW_EXPIRED


def test_caso_de_borda_comecou_no_minuto_14_e_salvou_no_16() -> None:
    # O prazo e o da hora em que o servidor recebe o pedido, nao a de quando a edicao
    # comecou no aparelho.
    message = _message()

    assert _refusal(message, now=SENT_AT + timedelta(minutes=14)) is None
    assert (
        _refusal(message, now=SENT_AT + timedelta(minutes=16)) is EditRefusal.WINDOW_EXPIRED
    )


def test_caso_de_borda_varias_edicoes_contam_o_prazo_do_envio() -> None:
    # Editada no minuto 10: a nova edicao continua limitada a 15 minutos do envio, e nao
    # a 15 minutos da edicao anterior.
    edited = _message(body="Bom dia!", edited_at=SENT_AT + timedelta(minutes=10))

    assert change_deadline(edited, WINDOW) == DEADLINE
    assert _refusal(edited, now=SENT_AT + timedelta(minutes=14)) is None
    assert _refusal(edited, now=DEADLINE + MICROSECOND) is EditRefusal.WINDOW_EXPIRED


def test_a_janela_vem_da_configuracao() -> None:
    message = _message()
    now = SENT_AT + timedelta(seconds=61)

    assert within_change_window(message, now, 120)
    assert not within_change_window(message, now, 60)


def test_sem_poder_escrever_a_edicao_e_recusada() -> None:
    # Conversa so leitura, canal manual sem liberacao ou colega inativo na 1 pra 1: a
    # mesma recusa do envio (`viewer.canPublish`).
    assert _refusal(_message(), publish_refusal=SendRefusal.NOT_ALLOWED) is (
        EditRefusal.NOT_ALLOWED
    )


def test_canal_geral_sem_a_permissao_de_publicar_e_403_antes_das_regras_da_conversa() -> None:
    # ADR-019: a permissao (403) e conferida antes das regras da conversa (409).
    assert (
        _refusal(_message(), publish_refusal=SendRefusal.MISSING_PERMISSION)
        is EditRefusal.MISSING_PERMISSION
    )
    assert (
        _refusal(_message(), editor="u-2", publish_refusal=SendRefusal.MISSING_PERMISSION)
        is EditRefusal.MISSING_PERMISSION
    )


def test_poder_escrever_e_conferido_antes_do_prazo() -> None:
    # Sem poder escrever, "Enviar como nova mensagem" (CHAT 31.07) tambem falharia: a
    # recusa e a da conversa, e nao a do prazo.
    late = SENT_AT + timedelta(hours=1)

    assert _refusal(_message(), now=late, publish_refusal=SendRefusal.NOT_ALLOWED) is (
        EditRefusal.NOT_ALLOWED
    )
    assert _refusal(_message(), editor="u-2", now=late) is EditRefusal.NOT_AUTHOR


def test_so_o_texto_e_editavel_por_padrao() -> None:
    assert EDITABLE_KINDS == frozenset({MessageKind.TEXT})


def test_caso_de_borda_kind_sem_legenda_editavel_e_recusado() -> None:
    # Figurinha e anexo (SPEC-029 e SPEC-030): o `kind` ainda nao existe aqui; um valor
    # fora da lista de editaveis faz o papel dele.
    sticker = _message(kind="sticker", body=None)

    assert _refusal(sticker) is EditRefusal.KIND_NOT_EDITABLE
    # A spec dona do tipo libera a legenda acrescentando o `kind` a lista.
    assert _refusal(sticker, editable_kinds=EDITABLE_KINDS | {"sticker"}) is None


# --- Exclusao pelo autor (T048) ----------------------------------------------------------


def _delete_refusal(
    message: Message,
    *,
    deleter: str = "u-1",
    now: datetime = SENT_AT + timedelta(minutes=5),
) -> DeleteRefusal | None:
    return author_delete_refusal(
        message, deleter_user_id=deleter, now=now, edit_window_seconds=WINDOW
    )


def test_o_autor_exclui_dentro_do_prazo() -> None:
    assert _delete_refusal(_message()) is None


def test_cenario_2_2_exclusao_vale_ate_o_limite_e_um_microssegundo_depois_nao() -> None:
    # O mesmo prazo da edicao, contado do envio pelo relogio do servidor.
    message = _message()

    assert _delete_refusal(message, now=DEADLINE) is None
    assert _delete_refusal(message, now=DEADLINE + MICROSECOND) is DeleteRefusal.WINDOW_EXPIRED


def test_exclusao_da_editada_conta_o_prazo_do_envio() -> None:
    edited = _message(body="Bom dia!", edited_at=SENT_AT + timedelta(minutes=10))

    assert _delete_refusal(edited, now=SENT_AT + timedelta(minutes=14)) is None
    assert _delete_refusal(edited, now=DEADLINE + MICROSECOND) is DeleteRefusal.WINDOW_EXPIRED


def test_mensagem_de_outra_pessoa_nao_e_a_regra_do_autor() -> None:
    # A remocao pela moderacao e a T069 (ADR-063); pela regra do autor, e recusada antes
    # do prazo, a qualquer tempo.
    assert _delete_refusal(_message(), deleter="u-2") is DeleteRefusal.NOT_AUTHOR
    late = SENT_AT + timedelta(days=2)
    assert _delete_refusal(_message(), deleter="u-2", now=late) is DeleteRefusal.NOT_AUTHOR


def test_n3_a_exclusao_do_autor_nao_depende_de_poder_escrever() -> None:
    # Diferente da edicao, a regra nao recebe a recusa de quem escreve (`canPublish`):
    # o autor que perdeu a liberacao ainda apaga o envio por engano.
    parameters = inspect.signature(author_delete_refusal).parameters
    assert "publish_refusal" not in parameters
    assert "publish_refusal" in inspect.signature(edit_refusal).parameters


def test_n4_a_propria_mensagem_do_dono_ou_de_quem_modera_segue_o_prazo() -> None:
    # A regra do autor nao recebe papel nem permissao: o dono da conversa ou quem tem
    # `chat.messages.moderate` exclui a propria mensagem so ate o prazo.
    parameters = set(inspect.signature(author_delete_refusal).parameters)
    assert parameters == {"message", "deleter_user_id", "now", "edit_window_seconds"}
    late = SENT_AT + timedelta(days=2)
    assert _delete_refusal(_message(), now=late) is DeleteRefusal.WINDOW_EXPIRED
