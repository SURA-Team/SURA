"""Leitura da pagina para a previa (SPEC-032, T033; cenarios 2.1 e 2.2; pesquisa R7)."""

from __future__ import annotations

import pytest

from chat_api.infrastructure.link_preview.page_metadata_parser import (
    parse_page_metadata,
)

FINAL = "https://www.example.com/blog/artigo"


def _parse(html: str | bytes, *, final_url: str = FINAL, charset: str | None = None):
    body = html.encode("utf-8") if isinstance(html, str) else html
    return parse_page_metadata(body, final_url=final_url, header_charset=charset)


def test_prefere_og_depois_twitter_depois_title_e_meta_description() -> None:
    page = """<html><head>
      <title>Titulo da aba</title>
      <meta name="description" content="Descricao comum">
      <meta name="twitter:title" content="Titulo twitter">
      <meta name="twitter:description" content="Descricao twitter">
      <meta property="og:title" content="Titulo og">
      <meta property="og:description" content="Descricao og">
      <meta property="og:site_name" content="Exemplo">
      <meta property="og:image" content="https://cdn.example.com/og.png">
      <meta name="twitter:image" content="https://cdn.example.com/tw.png">
    </head><body></body></html>"""

    metadata = _parse(page)

    assert metadata.title == "Titulo og"
    assert metadata.description == "Descricao og"
    assert metadata.site_name == "Exemplo"
    assert metadata.image_url == "https://cdn.example.com/og.png"


def test_sem_og_usa_twitter() -> None:
    metadata = _parse(
        """<head><title>Aba</title>
        <meta name="description" content="Comum">
        <meta name="twitter:title" content="TW">
        <meta property="twitter:description" content="TW desc">
        <meta name="twitter:image" content="/img/tw.jpg"></head>"""
    )

    assert metadata.title == "TW"
    assert metadata.description == "TW desc"
    assert metadata.image_url == "https://www.example.com/img/tw.jpg"


def test_sem_og_nem_twitter_usa_title_e_meta_description() -> None:
    metadata = _parse(
        '<head><TITLE>  Aba  da\n pagina </TITLE><META NAME="Description" CONTENT="Comum">'
        "</head>"
    )

    assert metadata.title == "Aba da pagina"
    assert metadata.description == "Comum"
    assert metadata.image_url is None


def test_og_image_secure_url_quando_nao_ha_og_image() -> None:
    metadata = _parse(
        '<head><meta property="og:image:secure_url" content="https://cdn.example.com/s.png">'
        '<meta name="twitter:image" content="https://cdn.example.com/tw.png"></head>'
    )

    assert metadata.image_url == "https://cdn.example.com/s.png"


def test_nome_do_site_cai_no_servidor_do_endereco_final() -> None:
    metadata = _parse(
        "<head><title>T</title></head>", final_url="https://noticias.example.org/x"
    )

    assert metadata.site_name == "noticias.example.org"


def test_imagem_relativa_e_resolvida_contra_o_endereco_final() -> None:
    assert _parse('<head><meta property="og:image" content="capa.png"></head>').image_url == (
        "https://www.example.com/blog/capa.png"
    )
    assert _parse(
        '<head><meta property="og:image" content="//cdn.example.com/a.png"></head>'
    ).image_url == "https://cdn.example.com/a.png"


def test_imagem_so_http_e_https() -> None:
    for value in (
        "javascript:alert(1)",
        "data:image/png;base64,AAAA",
        "ftp://example.com/a.png",
        "file:///etc/passwd",
    ):
        metadata = _parse(f'<head><meta property="og:image" content="{value}"></head>')
        assert metadata.image_url is None
        assert not metadata.has_preview_data


def test_entidades_decodificadas() -> None:
    metadata = _parse(
        "<head><title>Caf&eacute; &amp; P&atilde;o &#8212; &lt;b&gt;</title>"
        '<meta property="og:description" content="Fish &amp; Chips &quot;ok&quot;"></head>'
    )

    assert metadata.title == "Café & Pão — <b>"
    assert metadata.description == 'Fish & Chips "ok"'


def test_controles_e_direcao_removidos_e_cortes() -> None:
    metadata = _parse(
        f'<head><meta property="og:title" content="A\u202eB&#x200F;C\x01{"t" * 300}">'
        f'<meta property="og:description" content="{"d" * 400}">'
        f'<meta property="og:site_name" content="{"s" * 150}"></head>'
    )

    assert metadata.title.startswith("ABC")
    assert len(metadata.title) == 200
    assert len(metadata.description) == 300
    assert len(metadata.site_name) == 100


def test_codificacao_do_cabecalho() -> None:
    body = '<head><title>Ação</title></head>'.encode("iso-8859-1")

    assert _parse(body, charset="ISO-8859-1").title == "Ação"


def test_codificacao_do_meta_charset() -> None:
    body = '<head><meta charset="windows-1252"><title>Coração</title></head>'.encode(
        "cp1252"
    )
    assert _parse(body).title == "Coração"

    body = (
        '<head><meta http-equiv="Content-Type" content="text/html; charset=iso-8859-1">'
        "<title>São Paulo</title></head>"
    ).encode("iso-8859-1")
    assert _parse(body).title == "São Paulo"


def test_cabecalho_prevalece_sobre_o_meta_charset() -> None:
    body = '<head><meta charset="iso-8859-1"><title>Ação</title></head>'.encode()

    assert _parse(body, charset="utf-8").title == "Ação"


def test_sem_codificacao_usa_utf8_com_substituicao() -> None:
    body = b"<head><title>Bom \xff dia \xc3\xa9</title></head>"

    assert _parse(body).title == "Bom � dia é"
    assert _parse(body, charset="nao-existe").title == "Bom � dia é"


def test_le_so_ate_o_fim_do_head() -> None:
    metadata = _parse(
        "<html><head><title>T</title></head>"
        '<body><meta property="og:description" content="no corpo"></body></html>'
    )
    assert metadata.description is None

    metadata = _parse(
        '<html><body><meta property="og:image" content="https://cdn.example.com/x.png">'
    )
    assert metadata.image_url is None


def test_pagina_sem_titulo_descricao_e_imagem_nao_tem_previa() -> None:
    metadata = _parse('<head><meta property="og:site_name" content="So o nome"></head>')

    assert metadata.site_name == "So o nome"
    assert not metadata.has_preview_data
    assert not _parse(b"").has_preview_data
    assert not _parse("<head><title>   </title></head>").has_preview_data


def test_html_malformado_nao_quebra() -> None:
    metadata = _parse('<head><title>Aberto<meta property="og:description" content="x"')

    assert metadata.title is not None


@pytest.mark.parametrize("charset", ["base64", "hex", "zlib", "rot13", "idna", "punycode"])
def test_codificacao_que_nao_e_de_texto_cai_no_utf8(charset: str) -> None:
    # Revisao da SPEC-032: o `decode` levantava `LookupError`/`UnicodeError`, e o pedido
    # respondia 500 em vez de `unavailable` (N5), sem gravar linha no limite (N6).
    body = "<head><title>Ação</title></head>".encode()
    assert _parse(body, charset=charset).title == "Ação"
    meta = f'<head><meta charset="{charset}"><title>Ação</title></head>'.encode()
    assert _parse(meta).title == "Ação"
