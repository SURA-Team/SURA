"""Port dos e-mails do convite e da reativacao, com a senha temporaria e o link de download
(ADR-026, ADR-056).

O link de download nao passa por aqui: ele e da configuracao da Auth API e fica com quem
monta o e-mail (TASK-AUTH-041).
"""

from __future__ import annotations

from typing import Protocol


class InvitationEmailSender(Protocol):
    """Envia a senha temporaria em texto claro; levanta excecao se o envio nao for aceito."""

    def send_invitation_email(self, *, email: str, temporary_password: str) -> None: ...

    def send_reactivation_email(self, *, email: str, temporary_password: str) -> None: ...
