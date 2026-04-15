"""Testes unitarios do servico de hash de senha.

Estes testes protegem a base criptografica usada pelo RF-A01. O objetivo e
garantir que o comportamento de hashing e verificacao permaneca estavel antes
de ser reutilizado pelo caso de uso de autenticacao.
"""

from __future__ import annotations

from backend.auth.infrastructure.security import PasswordService


class TestPasswordService:
    """Valida o comportamento isolado de hashing e verificacao de senha."""

    def test_hash_password_returns_a_bcrypt_hash_instead_of_the_plain_password(self) -> None:
        # Instancia o service concreto que faz hash com bcrypt.
        password_service = PasswordService()

        # Gera um hash a partir da senha em texto puro.
        password_hash = password_service.hash_password("Sura@123")

        # O hash nao pode ser igual a senha original.
        assert password_hash != "Sura@123"
        # O prefixo "$2" indica um hash no formato esperado do bcrypt.
        assert password_hash.startswith("$2")

    def test_verify_password_returns_true_for_a_matching_password_and_hash(self) -> None:
        # Cria o service e gera um hash valido para o teste.
        password_service = PasswordService()
        stored_password_hash = password_service.hash_password("Sura@123")

        # Verifica a mesma senha que originou o hash.
        is_valid = password_service.verify_password("Sura@123", stored_password_hash)

        # A validacao deve passar quando senha e hash correspondem.
        assert is_valid is True

    def test_verify_password_returns_false_for_a_non_matching_password(self) -> None:
        # Gera um hash valido, mas vai comparar com outra senha.
        password_service = PasswordService()
        stored_password_hash = password_service.hash_password("Sura@123")

        # A senha diferente nao pode ser aceita.
        is_valid = password_service.verify_password("OutraSenha@123", stored_password_hash)

        # O retorno esperado e falha na verificacao.
        assert is_valid is False

    def test_verify_password_returns_false_when_the_stored_hash_is_invalid(self) -> None:
        # Usa o service real para validar o comportamento defensivo.
        password_service = PasswordService()

        # Forca um hash invalido para garantir falha segura.
        is_valid = password_service.verify_password("Sura@123", "hash-invalido")

        # O service deve retornar False em vez de quebrar o fluxo.
        assert is_valid is False
