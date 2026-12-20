"""E-mail unico do convite: assunto, senha e link no corpo (TASK-AUTH-041, ADR-026)."""

from __future__ import annotations

import re
from email.message import EmailMessage
from typing import Self

import pytest

from auth_api.application.temporary_password_generator import (
    TEMPORARY_PASSWORD_LENGTH,
    generate_temporary_password,
)
from auth_api.infrastructure.email_senders import (
    NoOpInvitationEmailSender,
    SmtpInvitationEmailSender,
    SmtpMailer,
)

LINK = "https://sura.local/app"
PASSWORD = "Ab3#Ab3#Ab3#Ab3#"
EMAIL = "carla.dias@exemplo.com"


class FakeSmtp:
    def __init__(self) -> None:
        self.messages: list[EmailMessage] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args) -> None:
        return None

    def send_message(self, message: EmailMessage) -> None:
        self.messages.append(message)


def _send(*, password: str = PASSWORD, email: str = EMAIL, link: str = LINK) -> EmailMessage:
    smtp = FakeSmtp()
    sender = SmtpInvitationEmailSender(
        mailer=SmtpMailer(host="mailpit", port=1025, timeout_seconds=5, client_factory=lambda: smtp),
        sender_address="nao-responda@sura.local",
        app_download_url=link,
    )

    sender.send_invitation_email(email=email, temporary_password=password)

    [message] = smtp.messages
    return message


def _bodies(message: EmailMessage) -> tuple[str, str]:
    text = message.get_body(preferencelist=("plain",)).get_content()
    html = message.get_body(preferencelist=("html",)).get_content()
    return text, html


def test_UmUnicoEmailComOAssuntoDoConteudoDosEmailsDoConvite() -> None:
    message = _send()

    assert message["Subject"] == "Boas-vindas à Rede Andrade: seu acesso ao S.U.R.A."
    assert message["To"] == EMAIL
    assert message["From"] == "nao-responda@sura.local"


def test_CorpoLevaASenhaOEmailEOLinkDeDownload() -> None:
    text, html = _bodies(_send())

    for body in (text, html):
        assert PASSWORD in body
        assert EMAIL in body
        assert LINK in body
        assert "24 horas" in body
    # O botao e o link alternativo abrem o link configurado.
    assert html.count(f'href="{LINK}"') == 2
    assert "Baixar o aplicativo" in html


def test_SenhaApareceSoNoBlocoDaSenha() -> None:
    text, html = _bodies(_send())

    assert text.count(PASSWORD) == 1
    assert html.count(PASSWORD) == 1


def test_TextosDoConteudoDosEmailsDoConvite() -> None:
    text, html = _bodies(_send())

    for expected in (
        "Olá! Boas-vindas à Rede Andrade",
        "E-MAIL DE ACESSO",
        "SENHA TEMPORÁRIA",
        "Como fazer o primeiro acesso",
        "Complete os seus dados e pronto — é só começar!",
        "use a senha do mais recente",
        "Por segurança, não compartilhe esta senha com ninguém.",
        "S.U.R.A. · Rede Andrade Hotéis",
    ):
        assert expected in text
        assert expected in html


def test_DadosVariaveisSaoEscapadosNoHtml() -> None:
    _, html = _bodies(_send(password="Ab3<Ab3&Ab3\"", link='https://sura.local/app?a=1&b="2"'))

    assert "Ab3&lt;Ab3&amp;Ab3&quot;" in html
    assert 'href="https://sura.local/app?a=1&amp;b=&quot;2&quot;"' in html
    assert "<Ab3" not in html


def test_SemLinkOEmailNaoEMontado() -> None:
    with pytest.raises(ValueError, match="APP_DOWNLOAD_URL"):
        SmtpInvitationEmailSender(
            mailer=SmtpMailer(host="mailpit", port=1025, timeout_seconds=5),
            sender_address="nao-responda@sura.local",
            app_download_url="",
        )


def test_GeradorNaoRepeteSenhas() -> None:
    assert len({generate_temporary_password() for _ in range(200)}) == 200


def test_GeradorUsaOFormatoCurtoEmDoisBlocos() -> None:
    # TASK-AUTH-042: `Kmpt-4829`, sem caracteres ambiguos.
    pattern = re.compile(r"^[A-HJ-NP-Z][a-km-z]{3}-[2-9]{4}$")

    for _ in range(200):
        password = generate_temporary_password()
        assert pattern.fullmatch(password), password
        assert len(password) == TEMPORARY_PASSWORD_LENGTH
        assert not set(password) & set("0O1lI")


def test_HtmlLevaLogoEIconesComoImagensInline() -> None:
    message = _send()
    _, html = _bodies(message)
    cids = [
        part["Content-ID"].strip("<>")
        for part in message.walk()
        if part.get_content_maintype() == "image"
    ]

    assert sorted(cids) == [
        "icone-confirmacao@sura",
        "icone-download@sura",
        "icone-seguranca@sura",
        "logo-sura@sura",
    ]
    for cid in cids:
        assert f'src="cid:{cid}"' in html
    assert message.get_content_type() == "multipart/alternative"


def test_EmailDaReativacaoTemAssuntoProprioEOMesmoLink() -> None:
    """SPEC-016, E-mail da reativacao: texto proprio, com o link da configuracao (ADR-056)."""
    smtp = FakeSmtp()
    sender = SmtpInvitationEmailSender(
        mailer=SmtpMailer(host="mailpit", port=1025, timeout_seconds=5, client_factory=lambda: smtp),
        sender_address="nao-responda@sura.local",
        app_download_url=LINK,
    )

    sender.send_reactivation_email(email=EMAIL, temporary_password=PASSWORD)

    [message] = smtp.messages
    assert message["Subject"] == "Seu acesso ao S.U.R.A. foi reativado"
    assert (message["To"], message["From"]) == (EMAIL, "nao-responda@sura.local")
    for body in _bodies(message):
        assert body.count(PASSWORD) == 1
        assert EMAIL in body
        assert LINK in body
        assert "Seu acesso foi reativado" in body
        assert "convite" not in body.lower()
    images = [part for part in message.walk() if part.get_content_maintype() == "image"]
    assert len(images) == 4


def test_NoOpDescartaOEmailDaReativacao() -> None:
    assert (
        NoOpInvitationEmailSender().send_reactivation_email(email=EMAIL, temporary_password=PASSWORD)
        is None
    )
