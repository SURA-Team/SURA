"""Implementacao concreta de seguranca para senha do auth-api."""

from __future__ import annotations

import bcrypt

# Politica do ADR-006. Mesmos nomes da TASK-AUTH-017, que a aplicara tambem ao reset;
# por ora, so a `changePassword` a usa (TASK-AUTH-039).
MAX_PASSWORD_BYTES = 72
MIN_PASSWORD_CHARACTERS = 8


class PasswordTooLongError(ValueError):
    """A senha excede o limite de bytes aceito pelo bcrypt."""


class PasswordPolicyError(ValueError):
    """Uma senha nova nao atende a politica de composicao."""


def validate_password_length(plain_password: str) -> None:
    """Ate 72 bytes em UTF-8, sem truncagem: acima disso o bcrypt ignoraria o resto."""

    if len(plain_password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise PasswordTooLongError("A senha deve ter no maximo 72 bytes em UTF-8.")


def validate_new_password(plain_password: str) -> None:
    """Aplica a politica somente a senhas novas: tamanho e as quatro classes."""

    validate_password_length(plain_password)
    if len(plain_password) < MIN_PASSWORD_CHARACTERS:
        raise PasswordPolicyError("A senha deve ter pelo menos 8 caracteres.")
    if not any(character.isupper() for character in plain_password):
        raise PasswordPolicyError("A senha deve conter uma letra maiuscula.")
    if not any(character.islower() for character in plain_password):
        raise PasswordPolicyError("A senha deve conter uma letra minuscula.")
    if not any(character.isdigit() for character in plain_password):
        raise PasswordPolicyError("A senha deve conter um numero.")
    if not any(
        not character.isalnum() and not character.isspace() for character in plain_password
    ):
        raise PasswordPolicyError("A senha deve conter um simbolo.")


class PasswordService:
    """Fornece hashing e verificacao de senha para a aplicacao."""

    def hash_password(self, plain_password: str) -> str:
        """Gera um hash `bcrypt` pronto para persistencia."""

        password_bytes = plain_password.encode("utf-8")
        password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
        return password_hash.decode("utf-8")

    def verify_password(self, plain_password: str, stored_password_hash: str | None) -> bool:
        """Compara a senha informada com o hash persistido.

        Em caso de hash invalido ou ausente (convidado sem senha definitiva), o servico
        retorna `False` para manter o fluxo de autenticacao previsivel.
        """

        if not stored_password_hash:
            return False

        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                stored_password_hash.encode("utf-8"),
            )
        except ValueError:
            return False
