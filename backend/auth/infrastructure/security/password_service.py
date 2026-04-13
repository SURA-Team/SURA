"""Implementação concreta de segurança para senha.

Este arquivo pertence à infraestrutura porque encapsula o uso de `bcrypt`,
que é um detalhe técnico da forma como o microsserviço protege credenciais.
"""

from __future__ import annotations

import bcrypt


class PasswordService:
    """Fornece hashing e verificação de senha para a aplicação."""

    def hash_password(self, plain_password: str) -> str:
        """Gera um hash `bcrypt` pronto para persistência."""

        password_bytes = plain_password.encode("utf-8")
        password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
        return password_hash.decode("utf-8")

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        """Compara a senha informada com o hash persistido.

        Em caso de hash inválido, o serviço retorna `False` em vez de lançar
        erro para manter o fluxo de autenticação previsível.
        """

        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                stored_password_hash.encode("utf-8"),
            )
        except ValueError:
            return False
