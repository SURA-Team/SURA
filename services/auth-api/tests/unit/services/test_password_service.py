"""Testes unitários do serviço de hash de senha.

Os cenários deste arquivo garantem que a base criptográfica do RF-A01 está
correta antes de ela ser reutilizada pelo serviço de autenticação.
"""

from __future__ import annotations

from auth_api.application.password_service import PasswordService


class TestPasswordService:
    """Valida o comportamento isolado de hashing e verificação de senha."""

    def test_hash_password_returns_a_bcrypt_hash_instead_of_the_plain_password(self) -> None:
        """Confirma que a senha nunca é retornada em texto puro."""

        password_service = PasswordService()

        password_hash = password_service.hash_password("Sura@123")

        assert password_hash != "Sura@123"
        assert password_hash.startswith("$2")

    def test_verify_password_returns_true_for_a_matching_password_and_hash(self) -> None:
        """Garante o caso positivo da validação de hash."""

        password_service = PasswordService()
        stored_password_hash = password_service.hash_password("Sura@123")

        is_valid = password_service.verify_password("Sura@123", stored_password_hash)

        assert is_valid is True

    def test_verify_password_returns_false_for_a_non_matching_password(self) -> None:
        """Garante que uma senha diferente não passa na validação."""

        password_service = PasswordService()
        stored_password_hash = password_service.hash_password("Sura@123")

        is_valid = password_service.verify_password("OutraSenha@123", stored_password_hash)

        assert is_valid is False

    def test_verify_password_returns_false_when_the_stored_hash_is_invalid(self) -> None:
        """Protege o fluxo contra hashes malformados ou corrompidos."""

        password_service = PasswordService()

        is_valid = password_service.verify_password("Sura@123", "hash-invalido")

        assert is_valid is False
