"""Serviço responsável por hashing e verificação de senha."""

from __future__ import annotations

import bcrypt


class PasswordService:
    """Encapsula a responsabilidade criptográfica ligada à senha do usuário."""

    def hash_password(self, plain_password: str) -> str:
        """Gera um hash `bcrypt` a partir de uma senha em texto puro."""

        password_bytes = plain_password.encode("utf-8")
        password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
        return password_hash.decode("utf-8")

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        """Compara a senha informada com o hash persistido."""

        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                stored_password_hash.encode("utf-8"),
            )
        except ValueError:
            return False
