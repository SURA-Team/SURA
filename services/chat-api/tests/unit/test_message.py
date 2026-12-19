"""Validacao do texto e previa da mensagem (SPEC-024, T014 e T016; pesquisa R10), e o
tipo, a entrada do envio e a situacao derivada (SPEC-031, T008)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.message import (
    BODY_MAX_LENGTH,
    BodyProblem,
    DeletionReason,
    InvalidMessageBodyError,
    InvalidMessageKindError,
    Message,
    MessageKind,
    MessageState,
    parse_kind,
    preview_body,
    validate_body,
    validate_send_input,
)


@pytest.mark.parametrize(
    "body",
    [
        "Check-in confirmado.",
        "Linha 1\nLinha 2\r\nLinha 3\tcom tabulacao",
        "Bom dia \U0001F600",
        # Emoji composto: a familia usa o caractere de uniao (categoria Cf), aceito.
        "\U0001F468‍\U0001F469‍\U0001F467",
        "  texto com espacos nas pontas  ",
    ],
)
def test_texto_valido_volta_sem_alteracao(body: str) -> None:
    assert validate_body(body) == body


def test_4000_pontos_de_codigo_e_o_limite() -> None:
    body = "a" * BODY_MAX_LENGTH
    assert validate_body(body) == body


def test_4001_pontos_de_codigo_e_recusado() -> None:
    with pytest.raises(InvalidMessageBodyError) as error:
        validate_body("a" * (BODY_MAX_LENGTH + 1))
    assert error.value.problem is BodyProblem.TOO_LONG


def test_emoji_conta_um_ponto_de_codigo() -> None:
    # 4.000 emoji de um ponto de codigo cabem; em UTF-16 seriam 8.000 unidades.
    body = "\U0001F600" * BODY_MAX_LENGTH
    assert validate_body(body) == body
    with pytest.raises(InvalidMessageBodyError):
        validate_body(body + "\U0001F600")


def test_texto_vazio_e_recusado() -> None:
    with pytest.raises(InvalidMessageBodyError) as error:
        validate_body("")
    assert error.value.problem is BodyProblem.EMPTY


@pytest.mark.parametrize("body", [" ", "   ", "\n\n", " \t\r\n ", "　"])
def test_texto_so_com_espacos_e_recusado(body: str) -> None:
    with pytest.raises(InvalidMessageBodyError) as error:
        validate_body(body)
    assert error.value.problem is BodyProblem.BLANK


@pytest.mark.parametrize("control", ["\x00", "\x07", "\x1b", "\x7f", "\x85"])
def test_caractere_de_controle_e_recusado(control: str) -> None:
    with pytest.raises(InvalidMessageBodyError) as error:
        validate_body(f"texto{control}texto")
    assert error.value.problem is BodyProblem.CONTROL_CHARACTER


def test_previa_corta_em_200_pontos_de_codigo() -> None:
    assert preview_body("curta") == "curta"
    body = "\U0001F600" * 250
    preview = preview_body(body)
    assert len(preview) == 200
    assert preview == "\U0001F600" * 200


# SPEC-031, T008: `kind`, a entrada do envio e a situacao derivada.

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
MESSAGE = Message(
    id="m-1",
    conversation_id="c-1",
    seq=1,
    author_user_id="u-1",
    client_message_id="cli-1",
    body="oi",
    created_at=NOW,
)


def test_kind_ausente_vale_text() -> None:
    assert parse_kind(None) is MessageKind.TEXT
    assert validate_send_input(None, "oi") == (MessageKind.TEXT, "oi")
    assert MESSAGE.kind is MessageKind.TEXT


def test_kind_text_explicito_e_aceito() -> None:
    assert validate_send_input("text", "oi") == (MessageKind.TEXT, "oi")


# `sticker` passou a ser enviado (SPEC-030, T061): outro valor faz o papel do desconhecido.
@pytest.mark.parametrize("kind", ["imagem", "TEXT", "", " text"])
def test_kind_desconhecido_e_recusado(kind: str) -> None:
    with pytest.raises(InvalidMessageKindError) as error:
        validate_send_input(kind, "oi")
    # O valor recebido nao vai na mensagem do erro (ADR-011).
    assert str(error.value) == "kind"
    assert error.value.__cause__ is None


def test_text_sem_body_e_recusado_no_campo_body() -> None:
    with pytest.raises(InvalidMessageBodyError) as error:
        validate_send_input("text", None)
    assert error.value.problem is BodyProblem.EMPTY
    with pytest.raises(InvalidMessageBodyError):
        validate_send_input(None, None)


def test_text_com_body_invalido_segue_a_regra_do_texto() -> None:
    with pytest.raises(InvalidMessageBodyError) as error:
        validate_send_input(None, "   ")
    assert error.value.problem is BodyProblem.BLANK


@pytest.mark.parametrize(
    ("edited_at", "deleted_at", "reason", "state"),
    [
        (None, None, None, MessageState.NORMAL),
        (NOW + timedelta(minutes=1), None, None, MessageState.EDITED),
        (None, NOW + timedelta(minutes=2), DeletionReason.AUTHOR, MessageState.DELETED),
        (
            NOW + timedelta(minutes=1),
            NOW + timedelta(minutes=2),
            DeletionReason.AUTHOR,
            MessageState.DELETED,
        ),
        (None, NOW + timedelta(days=3), DeletionReason.MODERATION, MessageState.REMOVED),
        (
            NOW + timedelta(minutes=1),
            NOW + timedelta(days=3),
            DeletionReason.MODERATION,
            MessageState.REMOVED,
        ),
    ],
    ids=[
        "normal",
        "editada",
        "apagada",
        "editada-e-apagada",
        "removida",
        "editada-e-removida",
    ],
)
def test_situacao_derivada_das_colunas(
    edited_at: datetime | None,
    deleted_at: datetime | None,
    reason: DeletionReason | None,
    state: MessageState,
) -> None:
    message = replace(
        MESSAGE,
        edited_at=edited_at,
        deleted_at=deleted_at,
        deleted_by_user_id="u-1" if deleted_at else None,
        deletion_reason=reason,
    )
    assert message.state is state
    assert message.is_deleted is (deleted_at is not None)
