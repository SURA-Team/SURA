"""Implementacoes de envio de e-mail do auth-api."""

from auth_api.infrastructure.email_senders.noop_password_reset_email_sender import (
    NoOpPasswordResetEmailSender,
)
from auth_api.infrastructure.email_senders.smtp_password_reset_email_sender import (
    SmtpPasswordResetEmailSender,
)

__all__ = ["NoOpPasswordResetEmailSender", "SmtpPasswordResetEmailSender"]
