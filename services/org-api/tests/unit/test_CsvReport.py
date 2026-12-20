"""Formato do CSV localizado (ADR-018 e TASK-ORG-003)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from org_api.domain.csv_report import (
    UTF8_BOM,
    build_csv,
    format_date_br,
    format_decimal_br,
    neutralize_formula,
)


def test_ArquivoComecaPelaMarcaDeOrdemDeByteDoUtf8() -> None:
    content = build_csv(["Setor"], [["Recepção"]])

    assert content[:3] == UTF8_BOM == b"\xef\xbb\xbf"


def test_SeparadorDeColunaEPontoEVirgulaELinhasTerminamEmCrLf() -> None:
    content = build_csv(["Setor", "Tipo"], [["Recepção", "Operacional"]]).decode("utf-8-sig")

    assert content == "Setor;Tipo\r\nRecepção;Operacional\r\n"


def test_AcentosSaoGravadosEmUtf8() -> None:
    content = build_csv(["Presença"], [["Hotéis"]])

    assert "Presença".encode() in content
    assert "Hotéis".encode() in content


def test_ValorComPontoEVirgulaVaiEntreAspasDuplasSemQuebrarAColuna() -> None:
    content = build_csv(["Setor", "Tipo"], [["TI; Redes", "Apoio"]]).decode("utf-8-sig")

    assert content.splitlines()[1] == '"TI; Redes";Apoio'


def test_ValorComAspasDuplasTemAsAspasDuplicadas() -> None:
    content = build_csv(["Setor"], [['Setor "Master"']]).decode("utf-8-sig")

    assert content.splitlines()[1] == '"Setor ""Master"""'


def test_ValorComQuebraDeLinhaVaiEntreAspas() -> None:
    content = build_csv(["Setor"], [["Linha 1\nLinha 2"]]).decode("utf-8-sig")

    assert content == 'Setor\r\n"Linha 1\nLinha 2"\r\n'


def test_DataSaiEmDiaMesAno() -> None:
    assert format_date_br(date(2026, 10, 5)) == "05/10/2026"


@pytest.mark.parametrize(
    ("value", "expected"),
    [(Decimal("12.5"), "12,50"), (3, "3,00"), (0.1, "0,10"), (Decimal("1234.567"), "1234,57")],
)
def test_DecimalSaiComVirgula(value: Decimal | float, expected: str) -> None:
    assert format_decimal_br(value) == expected


@pytest.mark.parametrize("text", ["=1+1", "+55", "-2", "@soma", "\tTab"])
def test_TextoQueOExcelLeriaComoFormulaGanhaApostrofo(text: str) -> None:
    assert neutralize_formula(text) == "'" + text


def test_TextoComumNaoMuda() -> None:
    assert neutralize_formula("Recepção") == "Recepção"


def test_FormulaNoNomeEhNeutralizadaNoArquivo() -> None:
    content = build_csv(["Setor"], [["=HYPERLINK(\"x\")"]]).decode("utf-8-sig")

    assert content.splitlines()[1].startswith("\"'=")
