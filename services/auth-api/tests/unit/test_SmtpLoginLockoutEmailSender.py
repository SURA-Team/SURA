"""E-mail de aviso de bloqueio do login (SPEC-003, T012; FR-016).

O texto ainda e provisorio (T021): estes testes conferem o que o e-mail precisa conter e o
que nao pode conter, e nao a redacao.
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


def test_TextoProvisorioEstaMarcadoNoCodigo() -> None:
    # T021 troca o texto pelo aprovado pela UX/UI e tira esta marca.
    from pathlib import Path

    from auth_api.infrastructure.email_senders import login_lockout_email_templates

    fonte = Path(login_lockout_email_templates.__file__).read_text(encoding="utf-8")
    assert "# TEXTO PROVISÓRIO: aguardando a UX/UI (SPEC-003, T021)" in fonte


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
