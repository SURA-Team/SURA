"""Resumo: contrato que permite validar senhas sem acoplar a aplicacao ao bcrypt."""

from __future__ import annotations

from typing import Protocol


class PasswordServicePort(Protocol):
    """Porta usada pela aplicação para validar senha sem acoplar infraestrutura."""

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool: ...
