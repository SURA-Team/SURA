"""Formato do CSV localizado dos relatorios (ADR-018 e TASK-ORG-003).

O arquivo abre direto no Excel em portugues do Brasil, sem etapa de importacao:
separador de coluna em ponto e virgula, UTF-8 com marca de ordem de byte, aspas duplas com
duplicacao interna, data em `dd/MM/aaaa` e separador decimal em virgula.
"""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable, Sequence
from datetime import date
from decimal import Decimal

CSV_DELIMITER = ";"
CSV_LINE_TERMINATOR = "\r\n"
UTF8_BOM = b"\xef\xbb\xbf"
CSV_MEDIA_TYPE = "text/csv; charset=utf-8"

# Um valor que comeca por um destes caracteres e lido como formula pelo Excel. Como os
# nomes sao digitados por pessoas, o valor e entregue com um apostrofo na frente.
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def format_date_br(value: date) -> str:
    """Data como `dd/MM/aaaa`."""

    return value.strftime("%d/%m/%Y")


def format_decimal_br(value: Decimal | float, places: int = 2) -> str:
    """Numero com a virgula como separador decimal e sem separador de milhar."""

    return f"{Decimal(str(value)):.{places}f}".replace(".", ",")


def neutralize_formula(value: str) -> str:
    """Impede que o Excel trate o texto como formula."""

    if value.startswith(_FORMULA_PREFIXES):
        return "'" + value

    return value


def build_csv(header: Sequence[str], rows: Sequence[Sequence[str]]) -> bytes:
    """Monta o arquivo: marca de ordem de byte, cabecalho e uma linha por registro.

    Um valor com ponto e virgula, aspas ou quebra de linha vai entre aspas duplas, e as
    aspas duplas internas sao duplicadas, para que a coluna nao quebre.
    """

    return csv_head(header) + csv_rows(rows)


def csv_head(header: Sequence[str]) -> bytes:
    """Inicio do arquivo enviado em blocos: marca de ordem de byte e cabecalho."""

    return UTF8_BOM + _encode([header])


def csv_rows(rows: Iterable[Sequence[str]]) -> bytes:
    """Linhas de um bloco, no formato de `build_csv`, para continuar o arquivo."""

    return _encode([neutralize_formula(cell) for cell in row] for row in rows)


def _encode(rows: Iterable[Sequence[str]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(
        buffer,
        delimiter=CSV_DELIMITER,
        quotechar='"',
        quoting=csv.QUOTE_MINIMAL,
        lineterminator=CSV_LINE_TERMINATOR,
    )
    writer.writerows(rows)

    return buffer.getvalue().encode("utf-8")
