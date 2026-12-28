"""Tabela de casos da SPEC-021 (contracts/regras-de-formato.md, "Casos de teste").

Os testes do aplicativo, em `apps/mobile/src/services/validation/__tests__/`, implementam
as mesmas linhas, para que servidor e aplicativo aceitem e recusem os mesmos valores
(SC-005).
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from sura_common.formats import (
    AREA_CODES,
    REASON_INVALID_AREA_CODE,
    REASON_INVALID_CHECK_DIGIT,
    REASON_INVALID_FORMAT,
    FormatValidationError,
    normalize_cnpj,
    normalize_phone,
    normalize_postal_code,
)

CNPJ_ACEITOS = [
    ("46905193000120", "46905193000120"),
    ("46.905.193/0001-20", "46905193000120"),
    (" 46 905 193 0001 20 ", "46905193000120"),
    ("12ABC34501DE35", "12ABC34501DE35"),
    ("12.abc.345/01de-35", "12ABC34501DE35"),
]

CNPJ_RECUSADOS = [
    ("46905193000121", REASON_INVALID_CHECK_DIGIT),
    ("12ABC34501DE36", REASON_INVALID_CHECK_DIGIT),
    ("00000000000000", REASON_INVALID_CHECK_DIGIT),
    ("4690519300012", REASON_INVALID_FORMAT),
    ("469051930001200", REASON_INVALID_FORMAT),
    ("12ABC34501DEA5", REASON_INVALID_FORMAT),
    ("4690519300012#", REASON_INVALID_FORMAT),
    ("12ÁBC34501DE35", REASON_INVALID_FORMAT),
]

CEP_ACEITOS = [
    ("80010000", "80010000"),
    ("80010-000", "80010000"),
    ("80.010-000", "80010000"),
    ("00000000", "00000000"),
]

CEP_RECUSADOS = [
    ("8001000", REASON_INVALID_FORMAT),
    ("800100000", REASON_INVALID_FORMAT),
    ("8001A000", REASON_INVALID_FORMAT),
]

TELEFONE_ACEITOS = [
    ("41999998888", "41999998888"),
    ("(41) 99999-8888", "41999998888"),
    ("+55 41 99999-8888", "41999998888"),
    ("+5541999998888", "41999998888"),
    ("4133334444", "4133334444"),
    ("(41) 3333-4444", "4133334444"),
    # DDD 55, do Rio Grande do Sul.
    ("55999998888", "55999998888"),
]

TELEFONE_RECUSADOS = [
    # O `55` sem `+` não é código de país.
    ("5541999998888", REASON_INVALID_FORMAT),
    # Celular sem o 9 depois do DDD.
    ("41899998888", REASON_INVALID_FORMAT),
    ("419999988", REASON_INVALID_FORMAT),
    ("41 9999A-8888", REASON_INVALID_FORMAT),
    ("+1 415 555 0100", REASON_INVALID_FORMAT),
    ("+55", REASON_INVALID_FORMAT),
    ("20999998888", REASON_INVALID_AREA_CODE),
    ("0133334444", REASON_INVALID_AREA_CODE),
]


@pytest.mark.parametrize(("entrada", "gravado"), CNPJ_ACEITOS)
def test_CnpjAceitoVoltaNaFormaGravada(entrada: str, gravado: str) -> None:
    assert normalize_cnpj(entrada) == gravado


@pytest.mark.parametrize(("entrada", "motivo"), CNPJ_RECUSADOS)
def test_CnpjRecusadoInformaOMotivo(entrada: str, motivo: str) -> None:
    _assert_recusado(normalize_cnpj, entrada, motivo)


@pytest.mark.parametrize(("entrada", "gravado"), CEP_ACEITOS)
def test_CepAceitoVoltaNaFormaGravada(entrada: str, gravado: str) -> None:
    assert normalize_postal_code(entrada) == gravado


@pytest.mark.parametrize(("entrada", "motivo"), CEP_RECUSADOS)
def test_CepRecusadoInformaOMotivo(entrada: str, motivo: str) -> None:
    _assert_recusado(normalize_postal_code, entrada, motivo)


@pytest.mark.parametrize(("entrada", "gravado"), TELEFONE_ACEITOS)
def test_TelefoneAceitoVoltaNaFormaGravada(entrada: str, gravado: str) -> None:
    assert normalize_phone(entrada) == gravado


@pytest.mark.parametrize(("entrada", "motivo"), TELEFONE_RECUSADOS)
def test_TelefoneRecusadoInformaOMotivo(entrada: str, motivo: str) -> None:
    _assert_recusado(normalize_phone, entrada, motivo)


def test_ListaDeDddsTemOs67CodigosDaAnatel() -> None:
    assert len(AREA_CODES) == 67
    assert {"11", "55", "99"} <= AREA_CODES
    assert not {"10", "20", "23", "25", "26", "29", "30", "36", "39", "40", "50", "52"} & AREA_CODES


@pytest.mark.parametrize("funcao", [normalize_cnpj, normalize_postal_code, normalize_phone])
def test_ValorQueNaoETextoEhRecusadoPorFormato(funcao: Callable[[str], str]) -> None:
    _assert_recusado(funcao, 41999998888, REASON_INVALID_FORMAT)  # type: ignore[arg-type]


def test_ErroNaoGuardaNemMostraOValorRecebido() -> None:
    with pytest.raises(FormatValidationError) as captured:
        normalize_cnpj("46.905.193/0001-21")

    error = captured.value
    texto = f"{error} {error!r} {error.args}"
    assert "46" not in texto
    assert "905" not in texto
    assert vars(error) == {"reason": REASON_INVALID_CHECK_DIGIT}


def _assert_recusado(funcao: Callable[[str], str], entrada: object, motivo: str) -> None:
    with pytest.raises(FormatValidationError) as captured:
        funcao(entrada)  # type: ignore[arg-type]

    assert captured.value.reason == motivo
