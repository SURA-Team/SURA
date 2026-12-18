"""ETag e If-Match do controle otimista de concorrencia (ADR-017). Copiado do org-api (D4)."""

from __future__ import annotations

import pytest

from tasks_api.api.etag import UNKNOWN_VERSION, format_etag, parse_if_match


def test_EtagTemOFormatoDoExemploDoContrato() -> None:
    assert format_etag(7) == '"v7"'


@pytest.mark.parametrize("version", [1, 7, 42, 1_000_000])
def test_IfMatchComOEtagDevolvidoVoltaAVersao(version: int) -> None:
    assert parse_if_match(format_etag(version)) == version


def test_IfMatchAceitaEspacosNasPontas() -> None:
    assert parse_if_match('  "v3" ') == 3


@pytest.mark.parametrize("value", [None, "", "   "])
def test_IfMatchAusenteOuVazioDevolveNone(value: str | None) -> None:
    assert parse_if_match(value) is None


@pytest.mark.parametrize("value", ["v3", '"3"', '"v0"', '"v-1"', '"v03"', "*", 'W/"v3"', '"v1","v2"'])
def test_IfMatchForaDoFormatoViraVersaoDesconhecida(value: str) -> None:
    assert parse_if_match(value) == UNKNOWN_VERSION
