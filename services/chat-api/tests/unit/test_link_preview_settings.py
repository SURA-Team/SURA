"""Configuracao da previa de links (SPEC-032, T005 e T006; ADR-051; plano, N14)."""

from __future__ import annotations

import pytest

from chat_api.settings import ChatSettings, LinkPreviewSettings, load_chat_settings

SECRET = "segredo-do-chat-de-teste-com-mais-de-32-caracteres"


def test_padroes_do_modelo_de_dados() -> None:
    preview = load_chat_settings({}).link_preview

    assert preview == LinkPreviewSettings()
    assert preview.enabled is True
    assert preview.ttl_seconds == 3600
    assert preview.max_per_minute == 20
    assert preview.image_max_per_minute == 60
    assert preview.page_timeout_seconds == 2.5
    assert preview.page_max_bytes == 524288
    assert preview.image_timeout_seconds == 3.0
    assert preview.image_max_bytes == 5242880
    assert preview.max_redirects == 3
    assert preview.blocked_hosts == ()
    assert preview.test_allowed_hosts == ()


def test_chat_settings_sem_argumentos_tem_a_previa_padrao() -> None:
    assert ChatSettings().link_preview == LinkPreviewSettings()


def test_le_as_variaveis() -> None:
    preview = load_chat_settings(
        {
            "CHAT_LINK_PREVIEW_ENABLED": "false",
            "CHAT_LINK_PREVIEW_TTL_SECONDS": "600",
            "CHAT_LINK_PREVIEW_MAX_PER_MINUTE": "5",
            "CHAT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE": "7",
            "CHAT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS": "1.5",
            "CHAT_LINK_PREVIEW_PAGE_MAX_BYTES": "1024",
            "CHAT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS": "4",
            "CHAT_LINK_PREVIEW_IMAGE_MAX_BYTES": "2048",
            "CHAT_LINK_PREVIEW_MAX_REDIRECTS": "0",
            "CHAT_LINK_PREVIEW_BLOCKED_HOSTS": " Sura.example.com., localhost ,,gateway",
            "CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS": "pagina-de-teste,PAGINA-DE-TESTE",
        }
    ).link_preview

    assert preview == LinkPreviewSettings(
        enabled=False,
        ttl_seconds=600,
        max_per_minute=5,
        image_max_per_minute=7,
        page_timeout_seconds=1.5,
        page_max_bytes=1024,
        image_timeout_seconds=4.0,
        image_max_bytes=2048,
        max_redirects=0,
        blocked_hosts=("sura.example.com", "localhost", "gateway"),
        test_allowed_hosts=("pagina-de-teste",),
    )


@pytest.mark.parametrize("valor", ["true", "TRUE", "1", "sim"])
def test_ligada_por_valor_verdadeiro(valor: str) -> None:
    assert load_chat_settings({"CHAT_LINK_PREVIEW_ENABLED": valor}).link_preview.enabled


@pytest.mark.parametrize(
    ("nome", "valor"),
    [
        ("CHAT_LINK_PREVIEW_ENABLED", "talvez"),
        ("CHAT_LINK_PREVIEW_TTL_SECONDS", "0"),
        ("CHAT_LINK_PREVIEW_MAX_PER_MINUTE", "-1"),
        ("CHAT_LINK_PREVIEW_IMAGE_MAX_PER_MINUTE", "0"),
        ("CHAT_LINK_PREVIEW_PAGE_TIMEOUT_SECONDS", "0"),
        ("CHAT_LINK_PREVIEW_PAGE_MAX_BYTES", "abc"),
        ("CHAT_LINK_PREVIEW_IMAGE_TIMEOUT_SECONDS", "-2"),
        ("CHAT_LINK_PREVIEW_IMAGE_MAX_BYTES", "0"),
        ("CHAT_LINK_PREVIEW_MAX_REDIRECTS", "-1"),
    ],
)
def test_recusa_valor_invalido(nome: str, valor: str) -> None:
    with pytest.raises(ValueError, match=nome):
        load_chat_settings({nome: valor})


@pytest.mark.parametrize("ambiente", ["local", "test", "TEST"])
def test_aceita_hosts_de_teste_em_local_e_test(ambiente: str) -> None:
    settings = load_chat_settings(
        {"SURA_ENV": ambiente, "CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS": "pagina-de-teste"}
    )

    assert settings.link_preview.test_allowed_hosts == ("pagina-de-teste",)


@pytest.mark.parametrize("ambiente", ["homolog", "prod"])
def test_recusa_hosts_de_teste_fora_de_local_e_test(ambiente: str) -> None:
    with pytest.raises(ValueError, match="CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS"):
        load_chat_settings(
            {
                "SURA_ENV": ambiente,
                "SERVICE_CLIENT_SECRET": SECRET,
                "CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS": "pagina-de-teste",
            }
        )


@pytest.mark.parametrize("ambiente", ["homolog", "prod"])
def test_homolog_e_prod_sobem_sem_hosts_de_teste(ambiente: str) -> None:
    settings = load_chat_settings(
        {
            "SURA_ENV": ambiente,
            "SERVICE_CLIENT_SECRET": SECRET,
            "CHAT_LINK_PREVIEW_TEST_ALLOWED_HOSTS": " , ",
            "CHAT_LINK_PREVIEW_BLOCKED_HOSTS": "sura.example.com",
        }
    )

    assert settings.link_preview.test_allowed_hosts == ()
    assert settings.link_preview.blocked_hosts == ("sura.example.com",)
