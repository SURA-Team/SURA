"""Normalizacao da busca de Solicitacoes (SPEC-023, T016; pesquisa R10; FR-011)."""

from __future__ import annotations

import pytest

from chat_api.domain.search_text import matches, normalize_search_text


def test_normaliza_sem_acento_e_sem_caixa() -> None:
    assert normalize_search_text("João ÁVILA") == "joao avila"
    assert normalize_search_text("Zé") == normalize_search_text("ze")


@pytest.mark.parametrize("search", ["ana", "ANA", "Âna", "prado", "ana pr"])
def test_trecho_do_nome_corresponde(search: str) -> None:
    assert matches("Ana Prado", search)


def test_sem_nome_nunca_corresponde() -> None:
    assert not matches(None, "ana")


def test_trecho_ausente_nao_corresponde() -> None:
    assert not matches("Ana Prado", "bruno")
