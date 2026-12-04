"""Aviso de bloqueio do login sem envio, para desenvolvimento e testes (SPEC-003, T017)."""

from __future__ import annotations

from datetime import datetime


class NoOpLoginLockoutEmailSender:
    """Recebe o aviso e descarta, sem provedor de e-mail. Proibido em producao."""

    def send_login_lockout_notice(self, *, email: str, blocked_until: datetime) -> None:
        del email, blocked_until
