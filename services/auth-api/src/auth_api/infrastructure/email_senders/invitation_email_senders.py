"""Envio dos e-mails do convite e da reativacao: SMTP (Mailpit local) e no-op (ADR-026, ADR-056)."""

from __future__ import annotations

from auth_api.infrastructure.email_senders.email_layout import build_message
from auth_api.infrastructure.email_senders.invitation_email_templates import (
    INVITATION_EMAIL_IMAGES,
    INVITATION_EMAIL_SUBJECT,
    render_invitation_email_html,
    render_invitation_email_text,
)
from auth_api.infrastructure.email_senders.reactivation_email_templates import (
    REACTIVATION_EMAIL_IMAGES,
    REACTIVATION_EMAIL_SUBJECT,
    render_reactivation_email_html,
    render_reactivation_email_text,
)
from auth_api.infrastructure.email_senders.smtp_mailer import SmtpMailer


class SmtpInvitationEmailSender:
    """Monta e envia o e-mail com a senha temporaria e o link de download, pelo SMTP do reset.

    O link vem da configuracao da Auth API (`APP_DOWNLOAD_URL`), igual para todos os
    convites; sem ele o e-mail nao e montado, para nunca sair incompleto (ADR-026).
    """

    def __init__(self, *, mailer: SmtpMailer, sender_address: str, app_download_url: str) -> None:
        if not app_download_url:
            raise ValueError("O e-mail do convite exige o link de download (APP_DOWNLOAD_URL).")

        self._mailer = mailer
        self._sender_address = sender_address
        self._app_download_url = app_download_url

    def send_invitation_email(self, *, email: str, temporary_password: str) -> None:
        message = build_message(
            subject=INVITATION_EMAIL_SUBJECT,
            sender=self._sender_address,
            recipient=email,
            text=render_invitation_email_text(
                email=email,
                temporary_password=temporary_password,
                app_download_url=self._app_download_url,
            ),
            html=render_invitation_email_html(
                email=email,
                temporary_password=temporary_password,
                app_download_url=self._app_download_url,
            ),
            images=INVITATION_EMAIL_IMAGES,
        )

        self._mailer.send(message)

    def send_reactivation_email(self, *, email: str, temporary_password: str) -> None:
        """E-mail da reativacao, com o mesmo link de download do convite (ADR-056)."""

        message = build_message(
            subject=REACTIVATION_EMAIL_SUBJECT,
            sender=self._sender_address,
            recipient=email,
            text=render_reactivation_email_text(
                email=email,
                temporary_password=temporary_password,
                app_download_url=self._app_download_url,
            ),
            html=render_reactivation_email_html(
                email=email,
                temporary_password=temporary_password,
                app_download_url=self._app_download_url,
            ),
            images=REACTIVATION_EMAIL_IMAGES,
        )

        self._mailer.send(message)


class NoOpInvitationEmailSender:
    """Descarta o e-mail, como o no-op do reset; proibido em producao."""

    def send_invitation_email(self, *, email: str, temporary_password: str) -> None:
        del email, temporary_password

    def send_reactivation_email(self, *, email: str, temporary_password: str) -> None:
        del email, temporary_password
