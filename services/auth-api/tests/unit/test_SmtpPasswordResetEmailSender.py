from __future__ import annotations

import smtplib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.message import EmailMessage
from typing import Self

import pytest

from auth_api.infrastructure.email_senders import SmtpPasswordResetEmailSender

CODE = "482913"


@dataclass
class FakeSmtpClient:
    RaiseOnSend: Exception | None = None
    SentMessages: list[EmailMessage] = field(default_factory=list)
    LoginCalls: list[tuple[str, str]] = field(default_factory=list)
    StartedTls: bool = False

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None

    def starttls(self) -> None:
        self.StartedTls = True

    def login(self, username: str, password: str) -> None:
        self.LoginCalls.append((username, password))

    def send_message(self, message: EmailMessage) -> None:
        if self.RaiseOnSend is not None:
            raise self.RaiseOnSend

        self.SentMessages.append(message)


def _build_sender(client: FakeSmtpClient, **overrides: object) -> SmtpPasswordResetEmailSender:
    params: dict[str, object] = {
        "host": "mailpit",
        "port": 1025,
        "sender_address": "no-reply@sura.local",
        "timeout_seconds": 5,
        "client_factory": lambda: client,
    }
    params.update(overrides)

    return SmtpPasswordResetEmailSender(**params)


def _send(sender: SmtpPasswordResetEmailSender) -> None:
    sender.send_password_reset_code(
        email="usuario@sura.local",
        code=CODE,
        expires_at=datetime(2026, 10, 22, 10, 10, tzinfo=UTC),
    )


def _plain_text_body(message: EmailMessage) -> str:
    part = message.get_body(preferencelist=("plain",))
    assert part is not None
    return part.get_content()


def _html_body(message: EmailMessage) -> str:
    part = message.get_body(preferencelist=("html",))
    assert part is not None
    return part.get_content()


def test_SendPasswordResetCodeMontaDestinatarioRemetenteEAssunto() -> None:
    client = FakeSmtpClient()

    _send(_build_sender(client))

    assert len(client.SentMessages) == 1
    message = client.SentMessages[0]
    assert message["To"] == "usuario@sura.local"
    assert message["From"] == "no-reply@sura.local"
    assert message["Subject"]
    assert CODE not in message["Subject"]


def test_MensagemEhMultipartComVersaoTextoSimplesEHtml() -> None:
    client = FakeSmtpClient()

    _send(_build_sender(client))

    message = client.SentMessages[0]
    plain_part = message.get_body(preferencelist=("plain",))
    html_part = message.get_body(preferencelist=("html",))

    assert message.is_multipart()
    assert message.get_content_type() == "multipart/alternative"
    assert plain_part is not None
    assert html_part is not None
    assert plain_part.get_content_type() == "text/plain"
    assert html_part.get_content_type() == "text/html"


@pytest.mark.parametrize("body", [_plain_text_body, _html_body], ids=["texto", "html"])
def test_CorpoContemOCodigoSemLinkDeRedefinicao(body) -> None:
    # TASK-AUTH-027: o e-mail leva o codigo de seis digitos, sem link nem deep link (ADR-014).
    client = FakeSmtpClient()

    _send(_build_sender(client))

    content = body(client.SentMessages[0])
    assert CODE in content
    assert "reset-password" not in content
    assert "?token=" not in content


@pytest.mark.parametrize("body", [_plain_text_body, _html_body], ids=["texto", "html"])
def test_CorpoInformaValidadeDeDezMinutos(body) -> None:
    client = FakeSmtpClient()

    _send(_build_sender(client))

    assert "10 minutos" in body(client.SentMessages[0])


def test_FalhaDoSmtpPropagaExcecao() -> None:
    client = FakeSmtpClient(RaiseOnSend=smtplib.SMTPException("mailpit indisponivel em teste"))

    with pytest.raises(smtplib.SMTPException):
        _send(_build_sender(client))


def test_UsaCredenciaisQuandoUsernameInformado() -> None:
    client = FakeSmtpClient()

    _send(_build_sender(client, username="smtp-user", password="smtp-pass"))

    assert client.LoginCalls == [("smtp-user", "smtp-pass")]


def test_NaoAutenticaQuandoUsernameAusente() -> None:
    client = FakeSmtpClient()

    _send(_build_sender(client))

    assert client.LoginCalls == []


def test_AssuntoETextosSeguemOFrameEmail02() -> None:
    client = FakeSmtpClient()

    _send(_build_sender(client))

    message = client.SentMessages[0]
    assert message["Subject"] == "Seu código para redefinir a senha do S.U.R.A."
    for body in (_plain_text_body(message), _html_body(message)):
        assert "Redefina a sua senha" in body
        assert "SEU CÓDIGO DE VERIFICAÇÃO" in body
        assert "Vale sempre o código mais recente." in body
        assert "S.U.R.A. · Rede Andrade Hotéis" in body


def test_HtmlLevaLogoEIconeComoImagensInline() -> None:
    # O logo e o icone do aviso vao como anexos `cid:`, dentro de um multipart/related.
    client = FakeSmtpClient()

    _send(_build_sender(client))

    message = client.SentMessages[0]
    html = _html_body(message)
    images = {
        part["Content-ID"]: part
        for part in message.walk()
        if part.get_content_maintype() == "image"
    }

    assert set(images) == {"<logo-sura@sura>", "<icone-seguranca@sura>"}
    for cid, part in images.items():
        assert f'src="cid:{cid.strip("<>")}"' in html
        assert part.get_content_type() == "image/png"
        assert part.get_payload(decode=True).startswith(b"\x89PNG")
