"""Figurinhas do pacote fixo (SPEC-030, T057; pesquisa R6; plano, N8; DEC-008 q3 e DEC-089
q2): a lista fechada de ids e as regras de `kind: sticker` no envio e na edicao.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from chat_api.domain.message import (
    EDITABLE_KINDS,
    BodyProblem,
    EditRefusal,
    InvalidMessageBodyError,
    InvalidMessageKindError,
    Message,
    MessageKind,
    edit_refusal,
    validate_send_input,
)
from chat_api.domain.sticker import (
    STICKER_IDS,
    InvalidStickerError,
    validate_sticker_id,
)

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)


def test_lista_fechada_tem_as_8_figurinhas_do_pacote() -> None:
    assert STICKER_IDS == tuple(f"sura-0{index}" for index in range(1, 9))


@pytest.mark.parametrize("sticker_id", ["sura-01", "sura-08"])
def test_id_da_lista_e_aceito(sticker_id: str) -> None:
    assert validate_sticker_id(sticker_id) == sticker_id


@pytest.mark.parametrize("sticker_id", [None, "", "sura-99", "SURA-01", "minha-figurinha"])
def test_id_fora_da_lista_e_recusado(sticker_id: str | None) -> None:
    with pytest.raises(InvalidStickerError):
        validate_sticker_id(sticker_id)


def test_envio_de_figurinha_sem_texto() -> None:
    assert validate_send_input("sticker", None, "sura-03") == (MessageKind.STICKER, None)


def test_figurinha_com_texto_e_recusada() -> None:
    with pytest.raises(InvalidMessageBodyError) as error:
        validate_send_input("sticker", "legenda", "sura-03")

    assert error.value.problem is BodyProblem.NOT_ALLOWED


def test_figurinha_sem_id_e_recusada() -> None:
    with pytest.raises(InvalidStickerError):
        validate_send_input("sticker", None, None)


def test_sticker_id_fora_de_figurinha_e_recusado() -> None:
    with pytest.raises(InvalidStickerError):
        validate_send_input("text", "Oi", "sura-01")
    with pytest.raises(InvalidStickerError):
        validate_send_input(None, "Oi", "sura-01")


def test_aviso_de_tarefa_continua_sem_envio_pelo_aparelho() -> None:
    with pytest.raises(InvalidMessageKindError):
        validate_send_input("taskCreated", None, None)


def test_figurinha_nao_e_editavel() -> None:
    sticker = Message(
        id="m-1",
        conversation_id="c-1",
        seq=1,
        author_user_id="u-1",
        client_message_id="00000000-0000-0000-0000-000000000001",
        body=None,
        created_at=NOW,
        kind=MessageKind.STICKER,
        sticker_id="sura-01",
    )

    assert MessageKind.STICKER not in EDITABLE_KINDS
    refusal = edit_refusal(
        sticker,
        editor_user_id="u-1",
        now=NOW,
        edit_window_seconds=900,
        publish_refusal=None,
    )
    assert refusal is EditRefusal.KIND_NOT_EDITABLE
