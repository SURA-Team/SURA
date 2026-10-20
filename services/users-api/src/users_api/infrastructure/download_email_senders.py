"""E-mail com o link de download do aplicativo (ADR-026, TASK-USER-005).

O e-mail nao contem segredo: a senha temporaria sai da Auth API, em outro e-mail. No
ambiente local, SMTP para o Mailpit, como a Auth API; em testes, um emissor que nao envia
nada. O provedor de homologacao e producao segue a TASK-INFRA-007.

PENDENTE: a origem do link de download depende das contas das lojas (TASK-INFRA-012);
ate la, o link vem de `APP_DOWNLOAD_URL`.
"""

from __future__ import annotations

import smtplib
from collections.abc import Callable
from contextlib import AbstractContextManager
from email.message import EmailMessage
from typing import Any

from users_api.application.errors import DownloadEmailUnavailableError

SUBJECT = "Convite para o SURA"


class SmtpDownloadEmailSender:
    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender_address: str,
        download_url: str,
        timeout_seconds: float,
        client_factory: Callable[[], AbstractContextManager[Any]] | None = None,
    ) -> None:
        self._sender_address = sender_address
        self._download_url = download_url
        self._client_factory = client_factory or (
            lambda: smtplib.SMTP(host, port, timeout=timeout_seconds)
        )

    def send_download_email(self, email: str) -> None:
        message = EmailMessage()
        message["Subject"] = SUBJECT
        message["From"] = self._sender_address
        message["To"] = email
        message.set_content(render_download_email_text(download_url=self._download_url))

        try:
            with self._client_factory() as client:
                client.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            raise DownloadEmailUnavailableError from exc


class NoOpDownloadEmailSender:
    """Descarta o e-mail; proibido em producao."""

    def send_download_email(self, email: str) -> None:
        del email


def render_download_email_text(*, download_url: str) -> str:
    return (
        "SURA - Convite\n"
        "\n"
        "Voce foi convidado para o SURA, o sistema da Rede Andrade.\n"
        "\n"
        "Baixe o aplicativo pelo link abaixo:\n"
        f"{download_url}\n"
        "\n"
        "Em outro e-mail, voce recebe a senha temporaria para o primeiro acesso. Ela vale\n"
        "por 24 horas.\n"
        "\n"
        "--\n"
        "Equipe SURA\n"
        "Este e um e-mail automatico, por favor nao responda.\n"
    )
