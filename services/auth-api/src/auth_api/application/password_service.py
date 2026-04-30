"""Implementacao concreta de seguranca para senha do auth-api."""

from __future__ import annotations

import bcrypt


class PasswordService:
    """Fornece hashing e verificacao de senha para a aplicacao."""

    def hash_password(self, plain_password: str) -> str:
        """Gera um hash `bcrypt` pronto para persistencia."""

        password_bytes = plain_password.encode("utf-8")
        password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
        return password_hash.decode("utf-8")

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        """Compara a senha informada com o hash persistido.

        Em caso de hash invalido, o servico retorna `False` para manter o fluxo
        de autenticacao previsivel.
        """

        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                stored_password_hash.encode("utf-8"),
            )
        except ValueError:
            return False
