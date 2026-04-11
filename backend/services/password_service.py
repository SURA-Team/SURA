from __future__ import annotations

import hashlib
import hmac
import secrets


class PasswordService:
    _algorithm = "sha256"
    _iterations = 120_000

    def hash_password(self, password: str, salt: str | None = None) -> str:
        normalized_salt = salt or secrets.token_hex(16)
        password_hash = self._derive_hash(password=password, salt=normalized_salt)
        return f"{normalized_salt}${password_hash}"

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        try:
            salt, expected_hash = stored_password_hash.split("$", 1)
        except ValueError:
            return False

        calculated_hash = self._derive_hash(password=plain_password, salt=salt)
        return hmac.compare_digest(calculated_hash, expected_hash)

    def _derive_hash(self, password: str, salt: str) -> str:
        return hashlib.pbkdf2_hmac(
            self._algorithm,
            password.encode("utf-8"),
            salt.encode("utf-8"),
            self._iterations,
        ).hex()
