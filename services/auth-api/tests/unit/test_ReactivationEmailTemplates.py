"""Textos do e-mail da reativacao (SPEC-016, secao "E-mail da reativacao" do `spec.md`)."""

from __future__ import annotations

from html import unescape

import pytest

from auth_api.infrastructure.email_senders.reactivation_email_templates import (
    REACTIVATION_EMAIL_SUBJECT,
    render_reactivation_email_html,
    render_reactivation_email_text,
)

EMAIL = "fabio@exemplo.com"
PASSWORD = "Kmpt-4829"
LINK = "https://sura.local/app"

# Copia literal da tabela do `spec.md`, na ordem dela, com o rodape comum aos e-mails do convite.
EXPECTED_TEXTS = (
    "Olá! Seu acesso foi reativado",
    ("O seu acesso ao S.U.R.A., o sistema da Rede Andrade Hotéis que conecta as nossas equipes, "
    "foi reativado. Use os dados abaixo para entrar de novo."),
    "E-MAIL DE ACESSO",
    "Use este e-mail para entrar no aplicativo.",
    "SENHA TEMPORÁRIA",
    ("Ela vale por 24 horas e só até você criar a sua nova senha. A senha que você usava antes "
    "não vale mais."),
    "Baixar o aplicativo",
    "Como voltar a entrar",
    "Abra o aplicativo no seu celular. Se ele não estiver instalado, baixe pelo botão acima.",
    "Entre com o seu e-mail e a senha temporária acima.",
    "Crie a sua nova senha e pronto — é só começar!",
    ('Se a senha temporária vencer, toque em "Esqueci minha senha" na tela de entrada para criar '
    "uma nova."),
    ("Por segurança, não compartilhe esta senha com ninguém. Se você não esperava este e-mail, "
    "pode ignorá-lo."),
    ("Este é um e-mail automático, por favor não responda. Em caso de dúvida, fale com o seu "
    "gestor ou com quem cuidou da sua contratação."),
)


def _render(**changes: str) -> dict[str, str]:
    values = {"email": EMAIL, "temporary_password": PASSWORD, "app_download_url": LINK, **changes}

    return {
        "texto": render_reactivation_email_text(**values),
        "html": render_reactivation_email_html(**values),
    }


def test_Assunto() -> None:
    assert REACTIVATION_EMAIL_SUBJECT == "Seu acesso ao S.U.R.A. foi reativado"


@pytest.mark.parametrize("version", ["texto", "html"])
def test_TextosDaSpecNaOrdem(version: str) -> None:
    """E-mail da reativacao: titulo, textos, rotulos, passos e aviso, em HTML e em texto."""
    body = unescape(_render()[version])

    positions = [body.index(text) for text in EXPECTED_TEXTS]
    assert positions == sorted(positions)


@pytest.mark.parametrize("version", ["texto", "html"])
def test_DadosVariaveis(version: str) -> None:
    """E-mail da reativacao: e-mail, senha uma vez so e link de download."""
    body = _render()[version]

    assert body.count(PASSWORD) == 1
    assert EMAIL in body
    assert LINK in body


def test_HtmlTemBotaoELinkAlternativo() -> None:
    html = _render()["html"]

    assert html.count(f'href="{LINK}"') == 2
    assert "O botão não funcionou? Copie e cole este link no navegador do seu celular:" in html


@pytest.mark.parametrize("version", ["texto", "html"])
def test_NaoFalaEmConviteNemNoVinculoNemNoAutocadastro(version: str) -> None:
    """E-mail da reativacao: sem convite, sem vinculo, sem quem reativou e sem autocadastro."""
    body = unescape(_render()[version]).lower()

    for forbidden in (
        "convite",
        "convid",
        "propriedade",
        "setor",
        "cargo",
        "reativado por",
        "complete os seus dados",
        "boas-vindas",
        "primeiro acesso",
    ):
        assert forbidden not in body


def test_DadosVariaveisSaoEscapadosNoHtml() -> None:
    html = _render(
        email='a"<b>@exemplo.com',
        temporary_password='Ab3<Ab3&"',
        app_download_url='https://sura.local/app?a=1&b="2"',
    )["html"]

    assert "Ab3&lt;Ab3&amp;&quot;" in html
    assert "a&quot;&lt;b&gt;@exemplo.com" in html
    assert 'href="https://sura.local/app?a=1&amp;b=&quot;2&quot;"' in html
