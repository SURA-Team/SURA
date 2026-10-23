"""Implementacoes de envio de e-mail do auth-api."""

from auth_api.infrastructure.email_senders.invitation_email_senders import (
    NoOpInvitationEmailSender,
    SmtpInvitationEmailSender,
)
from auth_api.infrastructure.email_senders.noop_password_reset_email_sender import (
    NoOpPasswordResetEmailSender,
)
from auth_api.infrastructure.email_senders.smtp_mailer import SmtpMailer
from auth_api.infrastructure.email_senders.smtp_password_reset_email_sender import (
    SmtpPasswordResetEmailSender,
)

__all__ = [
    "NoOpInvitationEmailSender",
    "NoOpPasswordResetEmailSender",
    "SmtpInvitationEmailSender",
    "SmtpMailer",
    "SmtpPasswordResetEmailSender",
]
