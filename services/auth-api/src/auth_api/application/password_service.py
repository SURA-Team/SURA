"""Implementacao concreta de seguranca para senha do auth-api."""

from __future__ import annotations

import bcrypt

BCRYPT_COST = 12
MAX_PASSWORD_BYTES = 72
MIN_PASSWORD_CHARACTERS = 8


class PasswordTooLongError(ValueError):
    """A senha excede o limite de bytes aceito pelo bcrypt."""


class PasswordPolicyError(ValueError):
    """Uma senha nova nao atende a politica de composicao."""


def _encode_password(plain_password: str) -> bytes:
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > MAX_PASSWORD_BYTES:
        raise PasswordTooLongError("A senha deve ter no maximo 72 bytes em UTF-8.")
    return password_bytes


def validate_password_length(plain_password: str) -> None:
    """Valida o limite efetivo de entrada antes de usar o bcrypt."""

    _encode_password(plain_password)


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

        password_bytes = _encode_password(plain_password)
        password_hash = bcrypt.hashpw(
            password_bytes, bcrypt.gensalt(rounds=BCRYPT_COST)
        )
        return password_hash.decode("utf-8")

    def verify_password(self, plain_password: str, stored_password_hash: str | None) -> bool:
        """Compara a senha informada com o hash persistido.

        Em caso de hash invalido ou ausente (convidado sem senha definitiva), o servico
        retorna `False` para manter o fluxo de autenticacao previsivel.
        """

        if not stored_password_hash:
            return False

        try:
            password_bytes = _encode_password(plain_password)
        except PasswordTooLongError:
            return False

        try:
            return bcrypt.checkpw(
                password_bytes,
                stored_password_hash.encode("utf-8"),
            )
        except ValueError:
            return False

    @staticmethod
    def needs_rehash(stored_password_hash: str) -> bool:
        """Indica se um hash bcrypt valido usa custo inferior ao vigente."""

        parts = stored_password_hash.split("$")
        return (
            len(parts) == 4
            and parts[1] in {"2a", "2b", "2y"}
            and parts[2].isdigit()
            and int(parts[2]) < BCRYPT_COST
        )
