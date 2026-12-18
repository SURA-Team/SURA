"""E-mail de aviso de bloqueio do login (SPEC-003, T012; FR-016).

O texto e o do frame EMAIL 03 - Bloqueio de login, entregue pela UX/UI (Bee) em 2026-12-09
(T021): estes testes conferem a redacao aprovada, o que o e-mail precisa conter e o que nao
pode conter.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.message import EmailMessage
from typing import Self

import pytest

from auth_api.infrastructure.email_senders import (
    NoOpLoginLockoutEmailSender,
    SmtpLoginLockoutEmailSender,
)
from auth_api.infrastructure.email_senders.login_lockout_email_templates import (
    LOGIN_LOCKOUT_EMAIL_SUBJECT,
    render_login_lockout_email_html,
    render_login_lockout_email_text,
)

BLOCKED_UNTIL = datetime(2026, 12, 4, 12, 5, tzinfo=UTC)


@dataclass
class FakeSmtpClient:
    SentMessages: list[EmailMessage] = field(default_factory=list)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None

    def starttls(self) -> None:
        return None

    def login(self, username: str, password: str) -> None:
        return None

    def send_message(self, message: EmailMessage) -> None:
        self.SentMessages.append(message)


def _enviar() -> EmailMessage:
    client = FakeSmtpClient()
    sender = SmtpLoginLockoutEmailSender(
        host="mailpit",
        port=1025,
        sender_address="no-reply@sura.local",
        timeout_seconds=5,
        client_factory=lambda: client,
    )

    sender.send_login_lockout_notice(
        email="ana@sura.local", blocked_until=BLOCKED_UNTIL
    )

    assert len(client.SentMessages) == 1
    return client.SentMessages[0]


def _corpos(message: EmailMessage) -> tuple[str, str]:
    text = message.get_body(preferencelist=("plain",))
    html = message.get_body(preferencelist=("html",))
    assert text is not None and html is not None
    return text.get_content(), html.get_content()


def test_EnviaParaOEmailBloqueadoComOAssunto() -> None:
    message = _enviar()

    assert message["To"] == "ana@sura.local"
    assert message["From"] == "no-reply@sura.local"
    assert message["Subject"] == LOGIN_LOCKOUT_EMAIL_SUBJECT


def test_CorpoAvisaDoBloqueioEOrientaARedefinirASenha() -> None:
    for corpo in _corpos(_enviar()):
        assert "bloquead" in corpo.lower()
        assert "redefin" in corpo.lower()


def test_CorpoNaoTemSenhaTokenNemCodigo() -> None:
    # FR-016: o aviso nunca leva senha, token nem codigo de recuperacao.
    texto = render_login_lockout_email_text()
    html = render_login_lockout_email_html()

    for corpo in (texto, html):
        minusculo = corpo.lower()
        assert "token" not in minusculo
        assert "código" not in minusculo and "codigo" not in minusculo
        assert "sua senha é" not in minusculo

    # Nenhuma sequencia de seis digitos, como o codigo de recuperacao. So no texto simples:
    # o HTML tem cores do layout, como #131927.
    assert not any(texto[i : i + 6].isdigit() for i in range(len(texto) - 5))


def test_AssuntoEOAprovadoPelaUxUi() -> None:
    assert LOGIN_LOCKOUT_EMAIL_SUBJECT == "Seu acesso ao S.U.R.A. foi bloqueado por 5 minutos"


def test_CorpoTemOTextoAprovadoPelaUxUi() -> None:
    texto = render_login_lockout_email_text()

    for trecho in (
        "Acesso bloqueado",
        ("A senha do seu acesso ao S.U.R.A. foi digitada errada várias vezes seguidas. "
         "Por segurança, bloqueamos a entrada na sua conta por 5 minutos."),
        "COMO VOLTAR A ENTRAR",
        "1. Espere 5 minutos e tente entrar de novo.",
        ('2. Ou redefina a senha no aplicativo, em "Esqueci minha senha". Quando a nova '
         "senha for criada, o bloqueio acaba na hora."),
        ("Se não foi você quem tentou entrar, alguém pode estar tentando acessar a sua "
         'conta. Recomendamos redefinir a senha no aplicativo, em "Esqueci minha senha".'),
        "Este é um e-mail automático, por favor não responda.",
    ):
        assert trecho in texto


def test_HtmlTemOCardComoVoltarAEntrar() -> None:
    html = render_login_lockout_email_html()

    assert "COMO VOLTAR A ENTRAR" in html
    assert "Espere 5 minutos e tente entrar de novo." in html
    assert "o bloqueio acaba na hora." in html


def test_TextoProvisorioSaiuDoCodigo() -> None:
    # T021 trocou o texto provisorio pelo aprovado pela UX/UI.
    from pathlib import Path

    from auth_api.infrastructure.email_senders import login_lockout_email_templates

    fonte = Path(login_lockout_email_templates.__file__).read_text(encoding="utf-8")
    assert "TEXTO PROVISÓRIO" not in fonte


def test_NoopNaoEnvia() -> None:
    NoOpLoginLockoutEmailSender().send_login_lockout_notice(
        email="ana@sura.local", blocked_until=BLOCKED_UNTIL
    )


def test_NoopERecusadoEmProducao() -> None:
    from auth_api.api.dependencies import _build_login_lockout_email_sender
    from auth_api.settings import AuthSettings

    with pytest.raises(ValueError, match="production"):
        _build_login_lockout_email_sender(
            AuthSettings(
                sura_env="production", password_reset_email_sender_backend="noop"
            )
        )


def test_MontagemSegueOBackendDosDemaisEmails() -> None:
    from auth_api.api.dependencies import _build_login_lockout_email_sender
    from auth_api.settings import AuthSettings

    assert isinstance(
        _build_login_lockout_email_sender(
            AuthSettings(password_reset_email_sender_backend="noop")
        ),
        NoOpLoginLockoutEmailSender,
    )
    assert isinstance(
        _build_login_lockout_email_sender(
            AuthSettings(
                password_reset_email_sender_backend="smtp",
                smtp_host="mailpit",
                password_reset_email_from="no-reply@sura.local",
            )
        ),
        SmtpLoginLockoutEmailSender,
    )
