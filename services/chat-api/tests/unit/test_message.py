"""Validacao do texto e previa da mensagem (SPEC-024, T014 e T016; pesquisa R10)."""

from __future__ import annotations

import pytest

from chat_api.domain.message import (
    BODY_MAX_LENGTH,
    BodyProblem,
    InvalidMessageBodyError,
    preview_body,
    validate_body,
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
