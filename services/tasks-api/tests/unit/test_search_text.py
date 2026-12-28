"""Regra de texto da busca (SPEC-039, T004; D1 e D2; cenario 1.2).

Os mesmos casos da SPEC-033: sem acento, sem caixa, simbolo vira espaco e so o comeco das
palavras. O casamento pelo comeco da palavra e conferido aqui com uma copia do que o
PostgreSQL faz com `termo:*`, e de novo contra o banco nos testes de integracao.
"""

from __future__ import annotations

import pytest

from tasks_api.domain.search_text import (
    fold,
    name_matches,
    search_document,
    search_terms,
    tsquery,
)


def _found(title: str, query: str, description: str | None = None) -> bool:
    """`to_tsvector('simple', doc) @@ to_tsquery('simple', 'a:* & b:*')`, em Python."""

    words = search_document(title, description).split()
    terms = search_terms(query)
    return bool(terms) and all(any(w.startswith(t) for w in words) for t in terms)


def test_documento_sem_acento_sem_caixa_e_com_titulo_e_descricao() -> None:
    assert search_document("Trocar LÂMPADA", "Quarto 204, ala B") == (
        "trocar lampada quarto 204 ala b"
    )


def test_descricao_ausente_conta_como_vazia() -> None:
    assert search_document("Repor toalhas", None) == "repor toalhas"


@pytest.mark.parametrize("query", ["lampada", "LÂMPADA", "Lâmpada", "lâmpada"])
def test_cenario_1_2_qualquer_grafia_encontra_a_mesma_tarefa(query: str) -> None:
    assert _found("Trocar lâmpada do 204", query)


def test_numero_encontra_o_quarto() -> None:
    assert _found("Vistoria do quarto 204", "204")


def test_o_comeco_da_palavra_encontra_e_o_meio_nao() -> None:
    assert _found("Trocar lâmpada", "tro")
    assert not _found("Trocar lâmpada", "rocar")
    assert not _found("Trocar lâmpada", "ampada")


def test_simbolo_vira_espaco_no_documento_e_na_consulta() -> None:
    assert search_document("Ver www.exemplo.com, R$ 10,50", None) == (
        "ver www exemplo com r 10 50"
    )
    assert search_terms("a-b") == ("a", "b")
    assert _found("Ver www.exemplo.com", "exemplo")


def test_todas_as_palavras_precisam_aparecer() -> None:
    assert _found("Trocar lâmpada do 204", "lampada 204")
    assert not _found("Trocar lâmpada do 204", "lampada 305")


def test_palavras_repetidas_viram_uma_so_e_a_consulta_so_com_simbolos_nao_tem_termo() -> None:
    assert search_terms("Lâmpada lampada") == ("lampada",)
    assert search_terms("?!") == ()


def test_tsquery_liga_o_comeco_das_palavras_por_e() -> None:
    assert tsquery(("lampada", "204")) == "lampada:* & 204:*"


def test_a_consulta_nao_monta_operador_do_tsquery() -> None:
    # `&`, `|`, `!`, `:` e parenteses viram espaco antes de chegar ao banco.
    assert search_terms("a & !b | (c):*") == ("a", "b", "c")


def test_nome_e_comparado_sem_acento_e_sem_caixa() -> None:
    assert fold("JOÃO") == "joao"
    assert name_matches("João Mendes", "joao")
    assert name_matches("Carla Mendes", "MEND")
    assert not name_matches("Carla Mendes", "souza")
