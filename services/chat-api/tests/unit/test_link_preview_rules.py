"""Regras da previa no dominio (SPEC-032, T035; cenarios 2.4 e 2.6; pesquisa R5, R7 e R9)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from chat_api.domain.link_preview import (
    LinkPreview,
    LinkPreviewStatus,
    PageMetadata,
    can_attach,
    clean_description,
    clean_site_name,
    clean_text,
    clean_title,
    expires_at_for,
    is_rate_limited,
    rate_limit_window_start,
)
from chat_api.domain.markdown import first_link
from chat_api.settings import load_chat_settings

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
AUTHOR = "usr_autor"
URL = "https://www.example.com/artigo"


def _ready(**changes) -> LinkPreview:
    preview = LinkPreview.ready(
        id="00000000-0000-4000-8000-0000000000aa",
        requested_by_user_id=AUTHOR,
        url=URL,
        metadata=PageMetadata(title="Artigo", site_name="example.com"),
        created_at=NOW - timedelta(minutes=5),
        ttl_seconds=3600,
    )
    return replace(preview, **changes)


def _attach(preview: LinkPreview, body: str, author: str = AUTHOR, now: datetime = NOW) -> bool:
    return can_attach(
        preview, author_user_id=author, message_first_link=first_link(body), now=now
    )


def test_liga_a_previa_de_quem_envia_pronta_valida_nao_usada_do_primeiro_link() -> None:
    assert _attach(_ready(), f"olha isso {URL} e mais nada")


def test_nao_liga_a_previa_de_outra_pessoa() -> None:
    assert not _attach(_ready(), f"olha {URL}", author="usr_outra")


def test_nao_liga_a_previa_vencida() -> None:
    preview = _ready()
    assert not _attach(preview, URL, now=preview.expires_at)
    assert not _attach(preview, URL, now=preview.expires_at + timedelta(seconds=1))
    assert _attach(preview, URL, now=preview.expires_at - timedelta(seconds=1))


def test_nao_liga_a_previa_ja_usada() -> None:
    assert not _attach(_ready(message_id="00000000-0000-4000-8000-0000000000bb"), URL)


def test_nao_liga_a_previa_do_segundo_link() -> None:
    body = f"primeiro https://outro.example.com e depois {URL}"
    assert not _attach(_ready(), body)


def test_nao_liga_sem_link_no_texto() -> None:
    assert not _attach(_ready(), "sem link nenhum")


def test_liga_o_www_pelo_endereco_com_https() -> None:
    preview = _ready(url="https://www.example.com/artigo")
    assert _attach(preview, "veja www.example.com/artigo")


def test_nao_liga_a_previa_indisponivel() -> None:
    preview = LinkPreview.unavailable(
        id="00000000-0000-4000-8000-0000000000cc",
        requested_by_user_id=AUTHOR,
        url=URL,
        created_at=NOW,
        ttl_seconds=3600,
    )
    assert preview.status is LinkPreviewStatus.UNAVAILABLE
    assert not _attach(preview, URL)


def test_validade_pela_configuracao() -> None:
    ttl = load_chat_settings({"CHAT_LINK_PREVIEW_TTL_SECONDS": "600"}).link_preview.ttl_seconds
    assert expires_at_for(NOW, ttl) == NOW + timedelta(minutes=10)
    assert expires_at_for(NOW, 3600) == NOW + timedelta(hours=1)
    with pytest.raises(ValueError):
        expires_at_for(NOW, 0)


def test_previa_pronta_tem_a_validade_do_pedido() -> None:
    preview = _ready()
    assert preview.expires_at == preview.created_at + timedelta(seconds=3600)


def test_limite_de_pedidos_por_minuto() -> None:
    assert rate_limit_window_start(NOW) == NOW - timedelta(minutes=1)
    assert not is_rate_limited(0, 20)
    assert not is_rate_limited(19, 20)
    assert is_rate_limited(20, 20)
    assert is_rate_limited(35, 20)


def test_previa_pronta_exige_titulo_descricao_ou_imagem() -> None:
    assert not PageMetadata(site_name="example.com").has_preview_data
    assert PageMetadata(description="d").has_preview_data
    assert PageMetadata(image_url="https://example.com/i.png").has_preview_data
    with pytest.raises(ValueError):
        LinkPreview.ready(
            id="x",
            requested_by_user_id=AUTHOR,
            url=URL,
            metadata=PageMetadata(site_name="example.com"),
            created_at=NOW,
            ttl_seconds=60,
        )


def test_previa_indisponivel_nao_guarda_dados() -> None:
    preview = LinkPreview.unavailable(
        id="x", requested_by_user_id=AUTHOR, url=URL, created_at=NOW, ttl_seconds=60
    )
    with pytest.raises(ValueError):
        replace(preview, title="t")
    with pytest.raises(ValueError):
        replace(preview, message_id="m")


def test_visao_na_mensagem_nao_leva_o_endereco_da_imagem() -> None:
    preview = _ready(image_source_url="https://cdn.example.com/i.png")
    view = preview.attached_view()

    assert view.has_image is True
    assert view.url == URL
    assert view.title == "Artigo"
    assert not hasattr(view, "image_source_url")
    assert _ready().attached_view().has_image is False


def test_limpeza_tira_controles_e_direcao_e_junta_espacos() -> None:
    assert clean_text("  Ola\n\tmundo\x00\x07  ", 50) == "Ola mundo"
    assert clean_text("a\u202eb\u200fc\u2066d\u061ce", 50) == "abcde"
    assert clean_text("linha\u2028outra\u2029fim", 50) == "linha outra fim"
    # O que une os emoji compostos fica.
    assert clean_text("familia \U0001f468\u200d\U0001f469\u200d\U0001f467", 50) == (
        "familia \U0001f468\u200d\U0001f469\u200d\U0001f467"
    )
    assert clean_text(" \n\t ", 50) is None
    assert clean_text(None, 50) is None


def test_cortes_em_200_300_e_100() -> None:
    assert len(clean_title("t" * 500)) == 200
    assert len(clean_description("d" * 500)) == 300
    assert len(clean_site_name("s" * 500)) == 100
    assert clean_title("\U0001f600" * 250) == "\U0001f600" * 200
