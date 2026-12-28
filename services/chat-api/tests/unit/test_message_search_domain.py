"""Dominio da busca no historico (SPEC-033, T008; pesquisa R1, R4, R5 e R6).

`search_document` (markdown, acento, caixa, simbolos, URL, numero), a consulta de texto
(frase, comeco de palavra, so letras e numeros), a validacao do `q` (minimo de 2, texto so
de simbolos, so filtros), o trecho (`build_excerpt`: corte, reticencias, acento
preservado) e o cursor da lista de pessoas.
"""

from __future__ import annotations

import pytest

from chat_api.domain.message_search import (
    ELLIPSIS,
    EXCERPT_MAX_LENGTH,
    InvalidSearchQueryError,
    build_excerpt,
    decode_people_cursor,
    encode_people_cursor,
    people_sort_key,
    search_document,
    text_query,
    validate_search_query,
)

# search_document


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("Chave do **Depósito**", "chave do deposito"),
        ("_ITÁLICO_ e ~~tachado~~ e `código`", "italico e tachado e codigo"),
        ("- item um\n- item dois", "item um item dois"),
        ("Veja www.exemplo.com/caminho?x=1", "veja www exemplo com caminho x 1"),
        ("[o site](https://exemplo.com.br)", "o site"),
        ("Total: R$ 10,50!", "total r 10 50"),
        ("e-mail: ana.silva@rede.com", "e mail ana silva rede com"),
        ("  linha\n\n\toutra   linha  ", "linha outra linha"),
        ("Straße AÇÃO", "strasse acao"),
        ("!!! ???", ""),
    ],
)
def test_search_document_tira_formatacao_acento_caixa_e_simbolos(
    body: str, expected: str
) -> None:
    assert search_document(body) == expected


def test_search_document_sem_texto_e_nulo() -> None:
    assert search_document(None) is None


def test_search_document_nao_deixa_espacos_nas_pontas() -> None:
    document = search_document("  **oi**  ")
    assert document == document.strip() == "oi"


# Consulta de texto


def test_consulta_e_frase_por_comeco_de_palavra() -> None:
    search = text_query("Chave do DEPÓ")
    assert search is not None
    assert search.words == ("chave", "do", "depo")
    assert search.ts_query == "chave:* <-> do:* <-> depo:*"
    # A mesma condicao sem a ordem, para o indice escolher os candidatos (R7).
    assert search.all_words_query == "chave:* & do:* & depo:*"
    assert search.is_phrase


def test_uma_palavra_nao_e_frase() -> None:
    search = text_query("Depósito")
    assert search is not None
    assert search.ts_query == search.all_words_query == "deposito:*"
    assert not search.is_phrase


@pytest.mark.parametrize("q", ["a & b | !c", "x:* <-> y", "(dep) 'o' \\ ósito"])
def test_consulta_nunca_leva_operador_do_postgresql(q: str) -> None:
    search = text_query(q)
    assert search is not None
    for word in search.words:
        assert word.isalnum()
    allowed = set("abcdefghijklmnopqrstuvwxyz0123456789:*<->& ")
    assert set(search.ts_query) <= allowed
    assert set(search.all_words_query) <= allowed


# Validacao do q (R4; plano, N8)


@pytest.mark.parametrize("q", ["a", " a ", "!!", "@#$%", "á"])
def test_q_de_uma_letra_ou_so_de_simbolos_e_recusado_no_campo_q(q: str) -> None:
    with pytest.raises(InvalidSearchQueryError) as error:
        validate_search_query(q, has_filters=True)
    assert error.value.field == "q"


def test_sem_q_e_sem_filtro_e_recusado_no_campo_q() -> None:
    with pytest.raises(InvalidSearchQueryError) as error:
        validate_search_query(None, has_filters=False)
    assert error.value.field == "q"


def test_sem_q_com_filtro_vale() -> None:
    assert validate_search_query(None, has_filters=True) is None


def test_duas_letras_valem() -> None:
    search = validate_search_query("dé", has_filters=False)
    assert search is not None and search.words == ("de",)


# Trecho (R6)


def test_trecho_curto_e_o_texto_sem_formatacao() -> None:
    assert build_excerpt("A **chave** do\n\nDepósito", ("deposito",)) == "A chave do Depósito"


def test_trecho_sem_q_e_o_comeco_com_reticencias() -> None:
    body = "palavra " * 40
    excerpt = build_excerpt(body, None)
    assert len(excerpt) <= EXCERPT_MAX_LENGTH
    assert excerpt.startswith("palavra palavra")
    assert excerpt.endswith(ELLIPSIS)


def test_trecho_longo_fica_em_torno_da_ocorrencia_com_acento_preservado() -> None:
    body = ("antes " * 50) + "a CHAVE do Depósito fica aqui " + ("depois " * 50)
    excerpt = build_excerpt(body, ("deposito",))
    assert len(excerpt) <= EXCERPT_MAX_LENGTH
    assert excerpt.startswith(ELLIPSIS) and excerpt.endswith(ELLIPSIS)
    assert "Depósito" in excerpt
    assert "CHAVE do Depósito" in excerpt


def test_trecho_com_a_ocorrencia_no_fim_corta_so_o_comeco() -> None:
    body = ("antes " * 60) + "o fim é a Senha"
    excerpt = build_excerpt(body, ("senha",))
    assert len(excerpt) == EXCERPT_MAX_LENGTH
    assert excerpt.startswith(ELLIPSIS)
    assert excerpt.endswith("o fim é a Senha")


def test_trecho_com_a_ocorrencia_no_comeco_corta_so_o_fim() -> None:
    body = "Depósito " + ("depois " * 60)
    excerpt = build_excerpt(body, ("deposito",))
    assert len(excerpt) == EXCERPT_MAX_LENGTH
    assert excerpt.startswith("Depósito")
    assert excerpt.endswith(ELLIPSIS)


def test_trecho_acha_a_frase_pelo_comeco_das_palavras() -> None:
    body = ("x " * 100) + "Chave-do Depósito" + (" y" * 100)
    excerpt = build_excerpt(body, ("chave", "do", "depo"))
    assert "Chave-do Depósito" in excerpt


def test_trecho_com_letra_que_vira_duas_mantem_a_posicao() -> None:
    body = ("Straße " * 30) + "alvo final"
    excerpt = build_excerpt(body, ("alvo",))
    assert excerpt.endswith("alvo final")


def test_trecho_sem_texto_e_vazio() -> None:
    assert build_excerpt(None, ("oi",)) == ""


# Cursor e ordem da lista de pessoas (R5)


def test_cursor_de_pessoas_vai_e_volta_com_o_mesmo_limit() -> None:
    cursor = encode_people_cursor("ana souza", "u-1", 30)
    assert decode_people_cursor(cursor, 30) == ("ana souza", "u-1")
    assert decode_people_cursor(cursor, 10) is None
    assert decode_people_cursor("nao-e-cursor", 30) is None


def test_ordem_das_pessoas_e_pelo_nome_sem_acento_e_caixa() -> None:
    names = [("Érica", "u-2"), ("ana", "u-3"), ("Bruno", "u-1"), (None, "u-4")]
    ordered = sorted(names, key=lambda item: people_sort_key(*item))
    assert [user_id for _, user_id in ordered] == ["u-4", "u-3", "u-1", "u-2"]
