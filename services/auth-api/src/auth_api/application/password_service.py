"""Serviço responsável por hashing e verificação de senha.

O RF-A01 exige armazenamento seguro de senha em hash. A documentação do projeto
aponta `bcrypt` como referência técnica, então este serviço encapsula esse
comportamento para deixá-lo isolado, simples de testar e fácil de reutilizar no
fluxo de autenticação.
"""

from __future__ import annotations

import bcrypt


class PasswordService:
    """Encapsula a responsabilidade criptográfica ligada à senha do usuário."""

    def hash_password(self, plain_password: str) -> str:
        """Gera um hash `bcrypt` a partir de uma senha em texto puro.

        O resultado retornado já está serializado como `str` para simplificar o
        armazenamento e o uso posterior pelo serviço de autenticação.
        """

        password_bytes = plain_password.encode("utf-8")
        password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
        return password_hash.decode("utf-8")

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        """Compara a senha informada com o hash persistido.

        Em caso de hash inválido ou corrompido, a função retorna `False` em vez
        de propagar erro, preservando um comportamento seguro e previsível para
        o fluxo de autenticação.
        """

        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                stored_password_hash.encode("utf-8"),
            )
        except ValueError:
            return False
