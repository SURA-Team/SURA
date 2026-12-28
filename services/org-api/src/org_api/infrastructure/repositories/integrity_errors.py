"""Qual restricao do banco uma gravacao violou.

Cada repositorio traduz em recusa (HTTP 409 ou 412) so a restricao que aquela recusa
descreve. Qualquer outra violacao, como a de um item do historico gravado na mesma transacao
(SPEC-012), segue como erro, para nao virar uma recusa falsa.
"""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError


def violates(exc: IntegrityError, constraint: str, sqlite_columns: str) -> bool:
    """Se a violacao e da restricao `constraint`.

    O SQLite dos testes unitarios nao da o nome da restricao, so as colunas na mensagem:
    `sqlite_columns` e o trecho delas (`tabela.coluna` ou `tabela.a, tabela.b`).
    """

    name = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    if name is not None:
        return name == constraint

    return f"UNIQUE constraint failed: {sqlite_columns}" in str(exc.orig)
