from __future__ import annotations

import smtplib
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.message import EmailMessage

import pytest

from auth_api.infrastructure.email_senders import SmtpPasswordResetEmailSender


@dataclass
class FakeSmtpClient:
    RaiseOnSend: Exception | None = None
    SentMessages: list[EmailMessage] = field(default_factory=list)
    LoginCalls: list[tuple[str, str]] = field(default_factory=list)
    StartedTls: bool = False

    def __enter__(self) -> "FakeSmtpClient":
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
        "reset_url_base": "http://localhost:5173/reset-password",
        "timeout_seconds": 5,
        "client_factory": lambda: client,
    }
    params.update(overrides)

    return SmtpPasswordResetEmailSender(**params)


def test_SendPasswordResetEmailMontaDestinatarioRemetenteEAssunto() -> None:
    client = FakeSmtpClient()
    sender = _build_sender(client)
    expires_at = datetime(2026, 6, 8, 12, 30, tzinfo=UTC)

    sender.send_password_reset_email(
        email="usuario@sura.local",
        raw_token="token-bruto-123",
        expires_at=expires_at,
    )

    assert len(client.SentMessages) == 1
    message = client.SentMessages[0]
    assert message["To"] == "usuario@sura.local"
    assert message["From"] == "no-reply@sura.local"
    assert message["Subject"]


def test_CorpoDoEmailContemLinkComTokenBruto() -> None:
    client = FakeSmtpClient()
    sender = _build_sender(client)
    expires_at = datetime(2026, 6, 8, 12, 30, tzinfo=UTC)

    sender.send_password_reset_email(
        email="usuario@sura.local",
        raw_token="token-bruto-123",
        expires_at=expires_at,
    )

    body = client.SentMessages[0].get_content()

    assert "http://localhost:5173/reset-password?token=token-bruto-123" in body


def test_CorpoDoEmailContemInformacaoDeExpiracao() -> None:
    client = FakeSmtpClient()
    sender = _build_sender(client)
    expires_at = datetime(2026, 6, 8, 12, 30, tzinfo=UTC)

    sender.send_password_reset_email(
        email="usuario@sura.local",
        raw_token="token-bruto-123",
        expires_at=expires_at,
    )

    body = client.SentMessages[0].get_content()

    assert expires_at.isoformat() in body


def test_FalhaDoSmtpPropagaExcecao() -> None:
    client = FakeSmtpClient(RaiseOnSend=smtplib.SMTPException("mailpit indisponivel em teste"))
    sender = _build_sender(client)

    with pytest.raises(smtplib.SMTPException):
        sender.send_password_reset_email(
            email="usuario@sura.local",
            raw_token="token-bruto-123",
            expires_at=datetime.now(UTC),
        )


def test_UsaCredenciaisQuandoUsernameInformado() -> None:
    client = FakeSmtpClient()
    sender = _build_sender(client, username="smtp-user", password="smtp-pass")

    sender.send_password_reset_email(
        email="usuario@sura.local",
        raw_token="token-bruto-123",
        expires_at=datetime.now(UTC),
    )

    assert client.LoginCalls == [("smtp-user", "smtp-pass")]


def test_NaoAutenticaQuandoUsernameAusente() -> None:
    client = FakeSmtpClient()
    sender = _build_sender(client)

    sender.send_password_reset_email(
        email="usuario@sura.local",
        raw_token="token-bruto-123",
        expires_at=datetime.now(UTC),
    )

    assert client.LoginCalls == []
