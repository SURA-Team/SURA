from __future__ import annotations

from backend.services.password_service import PasswordService


class TestPasswordService:
    def test_verify_password_returns_true_when_hash_matches_the_plain_password(self) -> None:
        password_service = PasswordService()
        stored_hash = password_service.hash_password("Sura@123", salt="fixed-salt")

        assert password_service.verify_password("Sura@123", stored_hash) is True

    def test_verify_password_returns_false_when_hash_does_not_match_the_plain_password(self) -> None:
        password_service = PasswordService()
        stored_hash = password_service.hash_password("Sura@123", salt="fixed-salt")

        assert password_service.verify_password("Sura@321", stored_hash) is False

    def test_verify_password_returns_false_when_hash_format_is_invalid(self) -> None:
        password_service = PasswordService()

        assert password_service.verify_password("Sura@123", "invalid-hash-format") is False
