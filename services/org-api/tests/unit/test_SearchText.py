"""Testes do texto de busca das listagens (FEAT-ORG-007 e TASK-ORG-011)."""

from __future__ import annotations

import pytest

from org_api.domain.search_text import document_digits, normalize_search_text


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Recepção", "recepcao"),
        ("  GOVERNANÇA  ", "governanca"),
        ("Hotel   Beira-Rio", "hotel beira-rio"),
    ],
)
def test_NormalizacaoIgnoraCaixaAcentoEEspacos(first: str, second: str) -> None:
    assert normalize_search_text(first) == normalize_search_text(second)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12.345.678/0001-90", "12345678000190"),
        ("12345678000190", "12345678000190"),
        (" 12.345 ", "12345"),
    ],
)
def test_DigitosDoCnpjIgnoramAMascara(text: str, expected: str) -> None:
    assert document_digits(text) == expected


@pytest.mark.parametrize("text", ["Hotel 2", "abc", "12.3a", "", "..-"])
def test_TextoComLetrasOuSemDigitosNaoViraCnpj(text: str) -> None:
    assert document_digits(text) is None
